"""
Kai Cenat (KAI) — Pyth Hermes + CoinGecko **test harness** (not Heatwave social oracle).

Demonstrates settlement/index plumbing separate from RAIN social CSV pipeline.
"""

from __future__ import annotations

from typing import Any

from heatwave.coingecko_client import fetch_sol_hourly_candles_safe
from heatwave.pyth_client import fetch_sol_usd_safe

KAI_ANCHOR_SOL = 148.0
KAI_DISPLAY_BASE = 245.1

MARK_SPREAD = 0.0004


def _scale_price(sol_px: float) -> float:
    if sol_px <= 0:
        return KAI_DISPLAY_BASE
    return KAI_DISPLAY_BASE * (sol_px / KAI_ANCHOR_SOL)


def _kai_vault_template() -> dict[str, Any]:
    lo = 12_500_000.0
    so = 9_800_000.0
    mx = 40_000_000.0
    tot = lo + so
    return {
        "marketSymbol": "KAI",
        "vaultTvlUsd": 28_000_000.0,
        "availableLiquidityUsd": 11_500_000.0,
        "insuranceFundUsd": 1_600_000.0,
        "maxOpenInterestUsd": mx,
        "longOpenInterestUsd": lo,
        "shortOpenInterestUsd": so,
        "utilizationPct": 100.0 * tot / mx if mx else 0.0,
        "longShortSkewPct": 100.0 * lo / tot if tot else 50.0,
    }


def kai_detail() -> dict[str, Any]:
    pyth = fetch_sol_usd_safe()
    if pyth is None:
        sol = KAI_ANCHOR_SOL
        oracle_usd = _scale_price(sol)
        mark_usd = oracle_usd * (1 + MARK_SPREAD)
        return {
            "symbol": "KAI",
            "name": "Kai Cenat",
            "tier": "Icon",
            "tag": "Pyth test harness · SOL index",
            "verified": True,
            "marketMode": "pyth_test",
            "simulation": False,
            "referenceAsset": "SOL/USD (Pyth Hermes)",
            "oracleSource": "pyth_offchain",
            "oracleStale": True,
            "priceUsd": mark_usd,
            "change24hPct": 0.0,
            "oraclePriceUsd": oracle_usd,
            "markPriceUsd": mark_usd,
            "oracleBasisPct": MARK_SPREAD * 100,
            "oracleBasis": MARK_SPREAD,
            "fundingRate8h": 0.0001,
            "volume24hUsd": 12e6,
            "openInterestUsd": 18e6,
            "pyth": None,
            "vault": _kai_vault_template(),
        }

    sol = float(pyth["priceUsd"])
    oracle_usd = _scale_price(sol)
    mark_usd = oracle_usd * (1 + MARK_SPREAD)
    basis = mark_usd / oracle_usd - 1.0 if oracle_usd else 0.0

    hourly = kai_candles("1h", max_bars=500)
    chg = 0.0
    if len(hourly) >= 25:
        chg = (hourly[-1]["close"] / hourly[-25]["close"] - 1.0) * 100.0

    return {
        "symbol": "KAI",
        "name": "Kai Cenat",
        "tier": "Icon",
        "tag": "Pyth test harness · SOL index",
        "verified": True,
        "marketMode": "pyth_test",
        "simulation": False,
        "referenceAsset": "SOL/USD (Pyth Hermes)",
        "oracleSource": "pyth_hermes",
            "oracleStale": bool(pyth.get("isStale")),
        "priceUsd": mark_usd,
        "change24hPct": chg,
        "oraclePriceUsd": oracle_usd,
        "markPriceUsd": mark_usd,
        "oracleBasisPct": basis * 100,
        "oracleBasis": basis,
        "fundingRate8h": 0.0001,
        "volume24hUsd": 12e6,
        "openInterestUsd": 18e6,
        "pyth": {
            "pair": pyth.get("pair"),
            "solUsd": sol,
            "confidenceUsd": pyth.get("confidenceUsd"),
            "confidencePct": pyth.get("confidencePct"),
            "publishTime": pyth.get("publishTime"),
            "ageSec": pyth.get("ageSec"),
            "maxAgeSec": pyth.get("maxAgeSec"),
            "priceFeedId": pyth.get("priceFeedId"),
        },
        "vault": _kai_vault_template(),
    }


def kai_candles(interval: str, max_bars: int = 500) -> list[dict[str, Any]]:
    interval = (interval or "1h").lower()
    days = 90 if interval in ("1w", "1m", "1mo") else 30
    raw = fetch_sol_hourly_candles_safe(days=days)
    if not raw:
        return []

    def scale_c(c: dict[str, Any]) -> dict[str, Any]:
        return {
            "time": c["time"],
            "open": _scale_price(c["open"]),
            "high": _scale_price(c["high"]),
            "low": _scale_price(c["low"]),
            "close": _scale_price(c["close"]),
            "oracle": _scale_price(c["oracle"]),
        }

    scaled = [scale_c(c) for c in raw]
    step = {"1h": 1, "4h": 4, "1d": 24, "1w": 168, "1m": 720, "1mo": 720}.get(interval, 1)
    if step == 1:
        return scaled[-max_bars:]

    out: list[dict[str, Any]] = []
    for i in range(0, len(scaled), step):
        chunk = scaled[i : i + step]
        if not chunk:
            continue
        out.append(
            {
                "time": chunk[-1]["time"],
                "open": chunk[0]["open"],
                "high": max(x["high"] for x in chunk),
                "low": min(x["low"] for x in chunk),
                "close": chunk[-1]["close"],
                "oracle": chunk[-1]["oracle"],
            }
        )
    return out[-max_bars:]


def kai_oracle_payload() -> dict[str, Any]:
    pyth = fetch_sol_usd_safe()
    detail = kai_detail()
    base: dict[str, Any] = {
        "symbol": "KAI",
        "marketMode": "pyth_test",
        "referenceAsset": detail.get("referenceAsset"),
        "displayOracleUsd": detail.get("oraclePriceUsd"),
        "displayMarkUsd": detail.get("markPriceUsd"),
    }
    if pyth:
        base["pyth"] = pyth
    return base


def kai_list_summary() -> dict[str, Any]:
    """Lightweight discovery row for Kai using kai_detail (cached Pyth inside fetch)."""
    d = kai_detail()
    spark = kai_candles("1h", max_bars=48)
    closes = [x["close"] for x in spark[-48:]] if spark else []
    return {
        "symbol": "KAI",
        "name": "Kai Cenat",
        "tier": "Icon",
        "marketMode": "pyth_test",
        "priceUsd": d["priceUsd"],
        "change24hPct": d["change24hPct"],
        "volume24hUsd": d["volume24hUsd"],
        "openInterestUsd": d["openInterestUsd"],
        "sparkline": closes if closes else [],
        "oracleConfigured": True,
    }
