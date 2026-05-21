from __future__ import annotations

import random
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from sqlalchemy import select

from heatwave.config import allow_synthetic_market_data, get_runtime_mode, is_production_mode
from heatwave.creator_registry import all_creators, get_creator
from heatwave.data_loader import (
    change_24h_at_index,
    get_candles_interval,
    get_row_at_index,
    sparkline_closes,
)
from heatwave.db import session_scope
from heatwave.kai_pyth_market import kai_candles, kai_detail, kai_list_summary, kai_oracle_payload
from heatwave.models import RecentTrade
from heatwave.oracle import latest_payload
from heatwave.pricing import funding_rate_8h
from heatwave.market_candle_builder import get_market_candles
from heatwave.rain_live_oracle import latest_social_snapshot, rain_live_candles, snapshot_to_public, social_oracle_status
from heatwave.rain_market import build_rain_detail, build_rain_list_entry, rain_latest_oracle_payload
from heatwave.simulator import current_row_index
from heatwave.social_oracle_loader import (
    rain_get_candles_interval,
    rain_get_row_at_index,
    rain_oracle_ready,
    rain_snapshot_row_index,
)
from heatwave.vault import vault_from_db

bp = Blueprint("markets", __name__, url_prefix="/api/markets")

INTERVALS = frozenset({"1m", "1min", "5m", "15m", "1h", "4h", "1d", "1w", "1mo"})


def _clav_summary(session) -> dict:
    idx = current_row_index(session)
    row = get_row_at_index(idx)
    d = row.to_dict()
    chg = change_24h_at_index(idx)
    spark = sparkline_closes(idx, 48)
    return {
        "symbol": "CLAV",
        "name": "Clavicular",
        "tier": "Prime",
        "marketMode": "simulation" if allow_synthetic_market_data() else "no_liquidity",
        "priceUsd": d["mark_price_usd"],
        "change24hPct": chg * 100.0,
        "volume24hUsd": d["market_volume_usd"],
        "openInterestUsd": d["open_interest_usd"],
        "sparkline": spark,
        "oraclePriceUsd": d["oracle_price_usd"],
        "markPriceUsd": d["mark_price_usd"],
        "oracleConfigured": True,
    }


@bp.get("")
def list_markets():
    with session_scope() as session:
        items = [_clav_summary(session), build_rain_list_entry(), kai_list_summary()]
        seen = {item["symbol"] for item in items}
        for creator in all_creators():
            if creator.symbol in seen:
                continue
            if not creator.has_any_source():
                continue
            live = latest_social_snapshot(session, creator.symbol)
            base = {
                "symbol": creator.symbol,
                "name": creator.name,
                "tier": creator.tier,
                "marketMode": "social_oracle",
                "platformsConfigured": creator.platforms_configured(),
            }
            if live is not None and live.confidence > 0:
                ts = live.timestamp_utc.replace(tzinfo=timezone.utc)
                items.append(
                    {
                        **base,
                        "priceUsd": live.mark_price_usd,
                        "change24hPct": 0.0,
                        "volume24hUsd": 0.0,
                        "openInterestUsd": 0.0,
                        "sparkline": [live.mark_price_usd],
                        "oracleConfigured": True,
                        "oracleStatus": "live" if live.confidence >= 0.95 else "partial",
                        "lastRefreshedAt": ts.isoformat(),
                        "lastFreshSec": max(0.0, (datetime.now(timezone.utc) - ts).total_seconds()),
                    }
                )
            else:
                items.append(
                    {
                        **base,
                        "priceUsd": 0.0,
                        "change24hPct": 0.0,
                        "volume24hUsd": 0.0,
                        "openInterestUsd": 0.0,
                        "sparkline": [],
                        "oracleConfigured": False,
                        "oracleStatus": "missing_live_snapshot",
                    }
                )
        return jsonify({"markets": items})


@bp.get("/<symbol>")
def market_detail(symbol: str):
    sym = symbol.upper()
    if sym == "CLAV":
        if is_production_mode():
            return jsonify({"symbol": "CLAV", "oracleStatus": "paused_oracle_unavailable", "marketStatus": "no_real_order_flow"}), 503
        with session_scope() as session:
            idx = current_row_index(session)
            row = get_row_at_index(idx)
            d = row.to_dict()
            vault = vault_from_db(session, "CLAV")
            mark = d["mark_price_usd"]
            oracle = d["oracle_price_usd"]
            fr = funding_rate_8h(
                mark,
                oracle,
                vault.long_open_interest_usd,
                vault.short_open_interest_usd,
                vault.max_open_interest_usd,
            )
            chg = change_24h_at_index(idx)
            return jsonify(
                {
                    "symbol": "CLAV",
                    "name": "Clavicular",
                    "tier": "Prime",
                    "tag": "Vault Perpetual · demo replay"
                    if allow_synthetic_market_data()
                    else "Vault Perpetual · no live flow",
                    "verified": True,
                    "marketMode": "simulation" if allow_synthetic_market_data() else "no_liquidity",
                    "runtimeMode": get_runtime_mode(),
                    "simulation": allow_synthetic_market_data(),
                    "oracleSource": "social_media_csv",
                    "priceUsd": mark,
                    "change24hPct": chg * 100.0,
                    "oraclePriceUsd": oracle,
                    "markPriceUsd": mark,
                    "oracleBasisPct": d["oracle_basis_pct"],
                    "oracleBasis": d["oracle_basis"],
                    "fundingRate8h": fr,
                    "levelScore": d["level_score"],
                    "momentumScore": d["momentum_score"],
                    "normalizedPopularityScore": d["normalized_popularity_score"],
                    "oracleConfidence": 100.0,
                    "volume24hUsd": d["market_volume_usd"],
                    "openInterestUsd": d["open_interest_usd"],
                    "vault": vault.to_dict(),
                }
            )

    if sym == "RAIN":
        return jsonify(build_rain_detail())

    if sym == "KAI":
        return jsonify(kai_detail())

    creator = get_creator(sym)
    if creator is not None:
        live = None
        status = None
        with session_scope() as session:
            live = latest_social_snapshot(session, sym)
            if live is not None and live.confidence > 0:
                status = snapshot_to_public(live, session=session)
        if live is not None and live.confidence > 0 and status is not None:
            return jsonify(
                {
                    "symbol": creator.symbol,
                    "name": creator.name,
                    "tier": creator.tier,
                    "tag": "Scraper social oracle · vault perpetual",
                    "verified": True,
                    "oracleStatus": status["oracleStatus"],
                    "marketMode": "social_oracle",
                    "oracleConfigured": True,
                    "oracleSource": "free_scraper_chain",
                    "priceUsd": status["markPriceUsd"],
                    "change24hPct": 0.0,
                    "oraclePriceUsd": status["fairPriceUsd"],
                    "markPriceUsd": status["markPriceUsd"],
                    "oracleBasisPct": 0.0,
                    "oracleBasis": 0.0,
                    "fundingRate8h": 0.0,
                    "levelScore": status["levelScore"],
                    "momentumScore": status["momentumScore"],
                    "normalizedPopularityScore": status["normalizedPopularityScore"],
                    "oracleConfidence": status["confidence"] * 100.0,
                    "volume24hUsd": 0.0,
                    "openInterestUsd": 0.0,
                    "socialOracle": status,
                }
            )
        return jsonify(
            {
                "symbol": creator.symbol,
                "name": creator.name,
                "tier": creator.tier,
                "tag": "Scraper social oracle",
                "marketMode": "social_oracle",
                "oracleConfigured": False,
                "oracleStatus": "missing_live_snapshot",
                "message": "No scraper oracle print yet. Use Refresh oracle to fetch public follower and engagement data.",
                "socialOracle": {"symbol": creator.symbol, "oracleStatus": "missing_live_snapshot", "confidence": 0.0},
            }
        )

    return jsonify({"error": "not_found"}), 404


@bp.get("/<symbol>/candles")
def candles(symbol: str):
    sym = symbol.upper()
    interval = request.args.get("interval", "1h").lower()
    if interval not in INTERVALS:
        return jsonify({"error": "unsupported_interval"}), 400

    if sym == "CLAV":
        if is_production_mode():
            return jsonify({"interval": interval, "candles": [], "oracleStatus": "no_real_order_flow"})
        with session_scope() as session:
            idx = current_row_index(session)
            return jsonify({"interval": interval, "candles": get_candles_interval(idx, interval)})

    if sym == "RAIN":
        if is_production_mode():
            with session_scope() as session:
                candles = rain_live_candles(session, interval)
            status = "ok" if candles else "no_real_order_flow"
            return jsonify({"interval": interval, "candles": candles, "oracleStatus": status})
        if not rain_oracle_ready():
            with session_scope() as session:
                candles = rain_live_candles(session, interval)
            status = "ok" if candles else "missing_data"
            return jsonify({"interval": interval, "candles": candles, "oracleStatus": status})
        return jsonify({"interval": interval, "candles": rain_get_candles_interval(interval)})

    if sym == "KAI":
        return jsonify({"interval": interval, "candles": kai_candles(interval)})

    if get_creator(sym) is not None:
        with session_scope() as session:
            candles = get_market_candles(session, sym, interval)
        return jsonify({"interval": interval, "candles": candles, "oracleStatus": "ok" if candles else "missing_data"})

    return jsonify({"interval": interval, "candles": []})


@bp.get("/<symbol>/oracle/latest")
def oracle_latest(symbol: str):
    sym = symbol.upper()
    if sym == "CLAV":
        if is_production_mode():
            return jsonify({"symbol": "CLAV", "oracleStatus": "paused_oracle_unavailable", "marketStatus": "no_real_order_flow"}), 503
        with session_scope() as session:
            idx = current_row_index(session)
            row = get_row_at_index(idx)
            return jsonify(latest_payload(row))
    if sym == "RAIN":
        return jsonify(rain_latest_oracle_payload())
    if sym == "KAI":
        return jsonify(kai_oracle_payload())
    if get_creator(sym) is not None:
        with session_scope() as session:
            return jsonify(social_oracle_status(session, sym))
    return jsonify({"error": "not_found"}), 404


@bp.get("/<symbol>/vault")
def vault(symbol: str):
    sym = symbol.upper()
    if sym == "CLAV":
        with session_scope() as session:
            v = vault_from_db(session, "CLAV")
            return jsonify(v.to_dict())
    if sym == "RAIN":
        detail = build_rain_detail()
        if detail.get("oracleStatus") == "missing_data":
            return jsonify({"oracleStatus": "missing_data"}), 404
        return jsonify(detail["vault"])
    if sym == "KAI":
        return jsonify(kai_detail()["vault"])
    return jsonify({"error": "not_found"}), 404


@bp.get("/<symbol>/recent-trades")
def recent_trades(symbol: str):
    sym = symbol.upper()
    limit = min(int(request.args.get("limit", "40")), 200)

    if sym == "CLAV":
        with session_scope() as session:
            idx = current_row_index(session)
            row = get_row_at_index(idx)
            q = (
                session.scalars(
                    select(RecentTrade)
                    .where(RecentTrade.market_symbol == "CLAV")
                    .order_by(RecentTrade.id.desc())
                    .limit(limit)
                )
                .all()
            )
            out = []
            for t in reversed(q):
                out.append(
                    {
                        "priceUsd": t.price_usd,
                        "sizeContracts": t.size_contracts,
                        "side": t.side,
                        "time": t.created_at.replace(tzinfo=timezone.utc).isoformat(),
                    }
                )
            if allow_synthetic_market_data():
                rng = random.Random(idx)
                tc = int(row.trade_count_1h)
                for _i in range(min(tc, 12)):
                    px = row.market_close_usd * (1 + rng.uniform(-0.001, 0.001))
                    sz = max(0.01, row.market_volume_contracts / max(tc, 1) * rng.uniform(0.5, 1.5))
                    side = "long" if rng.random() > 0.5 else "short"
                    ts = datetime.now(timezone.utc).isoformat()
                    out.append({"priceUsd": px, "sizeContracts": sz, "side": side, "time": ts, "synthetic": True})
            return jsonify({"trades": out[-limit:]})

    if sym == "RAIN":
        if is_production_mode():
            return jsonify({"trades": []})
        if not rain_oracle_ready():
            with session_scope() as session:
                candles = rain_live_candles(session, "1m", limit)
            out = []
            for c in candles[-limit:]:
                close = float(c["close"])
                volume = float(c.get("volume_usd", 0.0))
                side = "long" if close >= float(c["open"]) else "short"
                out.append(
                    {
                        "priceUsd": close,
                        "sizeContracts": max(0.01, volume / max(close, 1.0)),
                        "side": side,
                        "time": datetime.fromtimestamp(int(c["time"]), tz=timezone.utc).isoformat(),
                        "synthetic": True,
                    }
                )
            return jsonify({"trades": out[-limit:]})
        row = rain_get_row_at_index(rain_snapshot_row_index())
        rng = random.Random(rain_snapshot_row_index())
        tc = int(row.trade_count_1h)
        out = []
        for _i in range(min(tc, 12)):
            px = row.market_close_usd * (1 + rng.uniform(-0.001, 0.001))
            sz = max(0.01, row.market_volume_contracts / max(tc, 1) * rng.uniform(0.5, 1.5))
            side = "long" if rng.random() > 0.5 else "short"
            ts = datetime.now(timezone.utc).isoformat()
            out.append({"priceUsd": px, "sizeContracts": sz, "side": side, "time": ts, "synthetic": True})
        return jsonify({"trades": out[-limit:]})

    if sym == "KAI":
        return jsonify({"trades": []})

    if get_creator(sym) is not None:
        return jsonify({"trades": []})

    return jsonify({"trades": []})
