"""Heatwave settlement reference via Pyth Hermes (SOL/USD). Used by KAI test harness."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests

# Crypto.SOL/USD — Pyth price feed id (hex string for Hermes)
SOL_USD_FEED_ID = "0xef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d"

HERMES_LATEST = "https://hermes.pyth.network/api/latest_price_feeds"

_log = logging.getLogger(__name__)
_cache: dict[str, Any] = {"ts": 0.0, "payload": None}
CACHE_SEC = 10.0
DEFAULT_MAX_PRICE_AGE_SEC = 120


def _max_price_age_sec() -> int:
    try:
        return max(1, int(os.environ.get("PYTH_MAX_PRICE_AGE_SEC", DEFAULT_MAX_PRICE_AGE_SEC)))
    except ValueError:
        return DEFAULT_MAX_PRICE_AGE_SEC


def _parse_price_feed(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ValueError("invalid hermes price feed")
    price_obj = item.get("price") or {}
    if not isinstance(price_obj, dict):
        raise ValueError("invalid hermes price object")

    raw = int(price_obj.get("price", "0"))
    expo = int(price_obj.get("expo", 0))
    conf = int(price_obj.get("conf", "0"))
    publish_time = int(price_obj.get("publish_time", 0))
    price_usd = float(raw) * (10**expo)
    conf_usd = float(conf) * (10**expo)
    if price_usd <= 0:
        raise ValueError("non-positive pyth price")

    now_sec = int(time.time())
    age_sec = max(0, now_sec - publish_time) if publish_time else None
    max_age = _max_price_age_sec()
    confidence_pct = abs(conf_usd / price_usd) * 100.0 if price_usd else None
    is_stale = age_sec is None or age_sec > max_age

    return {
        "priceFeedId": SOL_USD_FEED_ID,
        "priceUsd": price_usd,
        "confidenceUsd": conf_usd,
        "confidencePct": confidence_pct,
        "publishTime": publish_time,
        "ageSec": age_sec,
        "maxAgeSec": max_age,
        "isStale": is_stale,
        "expo": expo,
        "source": "pyth_hermes",
        "pair": "SOL/USD",
    }


def fetch_sol_usd_hermes() -> dict[str, Any]:
    """Return latest SOL/USD from Pyth Hermes (HTTP). Raises on hard failure."""
    now = time.monotonic()
    if _cache["payload"] and (now - float(_cache["ts"])) < CACHE_SEC:
        return _cache["payload"]

    r = requests.get(HERMES_LATEST, params={"ids[]": SOL_USD_FEED_ID}, timeout=8)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, list) or not data:
        raise ValueError("empty hermes response")

    payload = _parse_price_feed(data[0])
    _cache["ts"] = now
    _cache["payload"] = payload
    return payload


def fetch_sol_usd_safe() -> dict[str, Any] | None:
    try:
        return fetch_sol_usd_hermes()
    except Exception as e:
        _log.warning("Pyth Hermes fetch failed: %s", e)
        return None
