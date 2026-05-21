"""
Historical SOL prices from CoinGecko — OHLC candles for **KAI Pyth test harness**
(index scaled from SOL spot until a native creator feed ships).
"""


from __future__ import annotations

import logging
import os
import time
from collections import defaultdict
from typing import Any

import requests

_log = logging.getLogger(__name__)
_cache: dict[str, Any] = {"key": None, "ts": 0.0, "prices": None}
CACHE_SEC = 60.0
COINGECKO_PUBLIC_BASE = "https://api.coingecko.com/api/v3"
COINGECKO_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
SOLANA_COIN_ID = "solana"


def _coingecko_base_and_headers() -> tuple[str, dict[str, str]]:
    key = os.environ.get("COINGECKO_PRO_API_KEY", "").strip()
    if not key:
        return COINGECKO_PUBLIC_BASE, {"accept": "application/json"}
    return COINGECKO_PRO_BASE, {"accept": "application/json", "x-cg-pro-api-key": key}


def _parse_market_chart_prices(payload: Any) -> list[tuple[int, float]]:
    if not isinstance(payload, dict):
        raise ValueError("CoinGecko response was not an object")
    raw = payload.get("prices")
    if not isinstance(raw, list):
        raise ValueError("CoinGecko response missing prices[]")

    out: list[tuple[int, float]] = []
    for pair in raw:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        try:
            ms = int(pair[0])
            px = float(pair[1])
        except (TypeError, ValueError):
            continue
        if ms <= 0 or px <= 0:
            continue
        out.append((ms // 1000, px))
    out.sort(key=lambda x: x[0])
    if not out:
        raise ValueError("CoinGecko response had no valid SOL prices")
    return out


def fetch_sol_prices_usd(days: int = 30) -> list[tuple[int, float]]:
    """Return list of (unix_sec, price_usd) sorted ascending."""
    days = min(max(int(days), 1), 90)
    cache_key = f"{SOLANA_COIN_ID}:usd:{days}"
    now = time.monotonic()
    if _cache["key"] == cache_key and _cache["prices"] is not None and (now - float(_cache["ts"])) < CACHE_SEC:
        return _cache["prices"]

    base, headers = _coingecko_base_and_headers()
    url = f"{base}/coins/{SOLANA_COIN_ID}/market_chart"
    r = requests.get(url, params={"vs_currency": "usd", "days": days}, headers=headers, timeout=12)
    r.raise_for_status()
    out = _parse_market_chart_prices(r.json())
    _cache["key"] = cache_key
    _cache["ts"] = now
    _cache["prices"] = out
    return out


def prices_to_hourly_ohlc(prices: list[tuple[int, float]]) -> list[dict[str, Any]]:
    """Bucket into UTC hours -> OHLC + oracle (=close)."""
    buckets: dict[int, list[float]] = defaultdict(list)
    for ts, px in prices:
        hour = ts - (ts % 3600)
        buckets[hour].append(px)
    hours_sorted = sorted(buckets.keys())
    candles: list[dict[str, Any]] = []
    for h in hours_sorted:
        series = buckets[h]
        if not series:
            continue
        o, c = series[0], series[-1]
        hi, lo = max(series), min(series)
        candles.append(
            {
                "time": h,
                "open": o,
                "high": hi,
                "low": lo,
                "close": c,
                "oracle": c * 0.9995,
            }
        )
    return candles


def fetch_sol_hourly_candles_safe(days: int = 30) -> list[dict[str, Any]]:
    try:
        p = fetch_sol_prices_usd(days=days)
        return prices_to_hourly_ohlc(p)
    except Exception as e:
        _log.warning("CoinGecko fetch failed: %s", e)
        return []
