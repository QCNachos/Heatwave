"""Sophie Rain — Heatwave social oracle (live adapters first, CSV fallback). Not Pyth."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from heatwave.config import is_production_mode
from heatwave.oracle import latest_payload
from heatwave.pricing import funding_rate_8h
from heatwave.db import session_scope
from heatwave.rain_live_oracle import latest_rain_snapshot, rain_live_status, snapshot_to_public
from heatwave.social_oracle_loader import (
    rain_change_24h_at_snapshot,
    rain_get_row_at_index,
    rain_oracle_ready,
    rain_snapshot_row_index,
    rain_sparkline,
)


def _vault_template_rain() -> dict[str, Any]:
    lo = 18_200_000.0
    so = 11_400_000.0
    mx = 55_000_000.0
    tot = lo + so
    return {
        "marketSymbol": "RAIN",
        "vaultTvlUsd": 42_000_000.0,
        "availableLiquidityUsd": 16_000_000.0,
        "insuranceFundUsd": 2_100_000.0,
        "maxOpenInterestUsd": mx,
        "longOpenInterestUsd": lo,
        "shortOpenInterestUsd": so,
        "utilizationPct": 100.0 * tot / mx if mx else 0.0,
        "longShortSkewPct": 100.0 * lo / tot if tot else 50.0,
    }


def build_rain_detail() -> dict[str, Any]:
    with session_scope() as session:
        live = latest_rain_snapshot(session)
        if live is not None and live.confidence > 0:
            status = snapshot_to_public(live, session=session)
            mark = float(status["markPriceUsd"])
            oracle = float(status["fairPriceUsd"])
            basis = mark / oracle - 1.0 if oracle else 0.0
            return {
                "symbol": "RAIN",
                "name": "Sophie Rain",
                "tier": "Icon",
                "tag": "Live social oracle · vault perpetual",
                "verified": True,
                "oracleStatus": status["oracleStatus"],
                "marketMode": "social_oracle",
                "oracleConfigured": True,
                "oracleSource": "instagram_x_live_adapters",
                "simulation": False,
                "snapshotNote": f"Live adapter snapshot · confidence {status['confidence']:.0%}",
                "priceUsd": mark,
                "change24hPct": 0.0,
                "oraclePriceUsd": oracle,
                "markPriceUsd": mark,
                "oracleBasisPct": basis * 100.0,
                "oracleBasis": basis,
                "fundingRate8h": 0.0001,
                "levelScore": status["levelScore"],
                "momentumScore": status["momentumScore"],
                "normalizedPopularityScore": status["normalizedPopularityScore"],
                "oracleConfidence": status["confidence"] * 100.0,
                "volume24hUsd": 8_420_000,
                "openInterestUsd": 24_350_000,
                "vault": _vault_template_rain(),
                "socialOracle": status,
            }

    if is_production_mode() or not rain_oracle_ready():
        with session_scope() as session:
            status = rain_live_status(session)
        if is_production_mode() and status.get("oracleStatus") not in {"live", "partial"}:
            status = {**status, "oracleStatus": "paused_oracle_unavailable"}
        return {
            "symbol": "RAIN",
            "name": "Sophie Rain",
            "tier": "Icon",
            "tag": "Social oracle",
            "oracleStatus": status.get("oracleStatus", "missing_data"),
            "marketMode": "social_oracle",
            "oracleConfigured": False,
            "simulation": False,
            "message": "No real live social snapshot yet. Configure Instagram/X credentials and refresh the oracle.",
            "socialOracle": status,
        }

    idx = rain_snapshot_row_index()
    row = rain_get_row_at_index(idx)
    d = row.to_dict()
    vault = _vault_template_rain()
    mark = d["mark_price_usd"]
    oracle = d["oracle_price_usd"]
    fr = funding_rate_8h(
        mark,
        oracle,
        vault["longOpenInterestUsd"],
        vault["shortOpenInterestUsd"],
        vault["maxOpenInterestUsd"],
    )
    chg = rain_change_24h_at_snapshot()
    return {
        "symbol": "RAIN",
        "name": "Sophie Rain",
        "tier": "Icon",
        "tag": "Social oracle · vault perpetual",
        "verified": True,
        "oracleStatus": "ok",
        "marketMode": "social_oracle",
        "oracleConfigured": True,
        "oracleSource": "social_media_csv",
        "simulation": False,
        "snapshotNote": "Uses latest hour in RAIN CSV (not tied to CLAV sim clock).",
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
        "vault": vault,
    }


def build_rain_list_entry() -> dict[str, Any]:
    """Discovery row + oracleConfigured flag."""
    base = {
        "symbol": "RAIN",
        "name": "Sophie Rain",
        "tier": "Icon",
        "marketMode": "social_oracle",
    }
    with session_scope() as session:
        live = latest_rain_snapshot(session)
        if live is not None and live.confidence > 0:
            ts = live.timestamp_utc.replace(tzinfo=timezone.utc)
            return {
                **base,
                "priceUsd": live.mark_price_usd,
                "change24hPct": 0.0,
                "volume24hUsd": 8_420_000,
                "openInterestUsd": 24_350_000,
                "oraclePriceUsd": live.fair_price_usd,
                "markPriceUsd": live.mark_price_usd,
                "sparkline": [live.mark_price_usd],
                "oracleConfigured": True,
                "oracleStatus": "ok",
                "lastRefreshedAt": ts.isoformat(),
                "lastFreshSec": max(0.0, (datetime.now(timezone.utc) - ts).total_seconds()),
            }
    if is_production_mode() or not rain_oracle_ready():
        return {
            **base,
            "priceUsd": 428.75,
            "change24hPct": 12.48,
            "volume24hUsd": 8_420_000,
            "openInterestUsd": 24_350_000,
            "sparkline": [],
            "oracleConfigured": False,
            "oracleStatus": "paused_oracle_unavailable" if is_production_mode() else "missing_data",
        }
    idx = rain_snapshot_row_index()
    row = rain_get_row_at_index(idx)
    d = row.to_dict()
    return {
        **base,
        "priceUsd": d["mark_price_usd"],
        "change24hPct": rain_change_24h_at_snapshot() * 100.0,
        "volume24hUsd": d["market_volume_usd"],
        "openInterestUsd": d["open_interest_usd"],
        "oraclePriceUsd": d["oracle_price_usd"],
        "markPriceUsd": d["mark_price_usd"],
        "sparkline": rain_sparkline(48),
        "oracleConfigured": True,
    }


def rain_latest_oracle_payload() -> dict[str, Any]:
    with session_scope() as session:
        live = latest_rain_snapshot(session)
        if live is not None:
            return snapshot_to_public(live)
    if is_production_mode() or not rain_oracle_ready():
        return {"symbol": "RAIN", "oracleStatus": "missing_data"}
    row = rain_get_row_at_index(rain_snapshot_row_index())
    return latest_payload(row)
