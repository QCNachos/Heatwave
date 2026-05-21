from __future__ import annotations

import requests

from .config import get_config


def latest_oracle(symbol: str | None = None) -> dict:
    cfg = get_config()
    sym = (symbol or cfg.market_symbol).upper()
    try:
        res = requests.get(f"{cfg.api_url}/api/oracle/{sym}/status", timeout=10)
        res.raise_for_status()
        return res.json()
    except Exception:
        return {
            "symbol": sym,
            "oracleStatus": "unavailable",
            "fairPriceUsd": 100.0,
            "markPriceUsd": 100.0,
            "confidence": 0.0,
        }


def latest_market(symbol: str | None = None) -> dict:
    cfg = get_config()
    sym = (symbol or cfg.market_symbol).upper()
    try:
        res = requests.get(f"{cfg.api_url}/api/markets/{sym}", timeout=10)
        res.raise_for_status()
        return res.json()
    except Exception:
        oracle = latest_oracle(sym)
        return {
            "symbol": sym,
            "markPriceUsd": oracle.get("markPriceUsd") or oracle.get("fairPriceUsd") or 100.0,
            "oraclePriceUsd": oracle.get("fairPriceUsd") or 100.0,
            "fundingRate8h": 0.0,
            "openInterestUsd": 0.0,
        }
