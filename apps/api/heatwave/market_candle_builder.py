from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.config import allow_synthetic_market_data
from heatwave.models import SocialMarketCandle, SocialOracleSnapshot

RESAMPLE_RULES = {"5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h", "1d": "1D", "1w": "1W"}


def _floor_minute(dt: datetime) -> datetime:
    aware = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return aware.astimezone(timezone.utc).replace(second=0, microsecond=0)


def _latest_candle(session: Session, market_symbol: str) -> SocialMarketCandle | None:
    return session.scalars(
        select(SocialMarketCandle)
        .where(SocialMarketCandle.market_symbol == market_symbol, SocialMarketCandle.interval == "1m")
        .order_by(SocialMarketCandle.timestamp_utc.desc())
        .limit(1)
    ).first()


def generate_demo_market_candles(
    session: Session,
    oracle_print: SocialOracleSnapshot,
    until: datetime | None = None,
    force_next: bool = False,
) -> int:
    """Demo-only market motion between sparse oracle prints."""
    if not allow_synthetic_market_data():
        return 0
    until_min = _floor_minute(until or oracle_print.timestamp_utc)
    latest = _latest_candle(session, oracle_print.market_symbol)
    start = _floor_minute(oracle_print.timestamp_utc)
    prev_close = float(oracle_print.mark_price_usd)
    if latest is not None:
        start = _floor_minute(latest.timestamp_utc) + timedelta(minutes=1)
        prev_close = float(latest.close_usd)
    if force_next and start > until_min:
        until_min = start
    if start > until_min:
        return 0

    created = 0
    target = float(oracle_print.mark_price_usd)
    oracle = float(oracle_print.fair_price_usd)
    cursor = start
    while cursor <= until_min:
        seed = int(cursor.timestamp()) + int(oracle * 100)
        rng = random.Random(seed)
        drift = (target - prev_close) * 0.18
        noise = rng.uniform(-0.0012, 0.0012) * max(prev_close, 1.0)
        seasonal = math.sin((cursor.minute / 60.0) * math.pi) * max(target, 1.0) * 0.0005
        close = max(0.01, prev_close + drift + noise + seasonal)
        high = max(prev_close, close) * (1.0 + rng.uniform(0.0, 0.0009))
        low = min(prev_close, close) * (1.0 - rng.uniform(0.0, 0.0009))
        volume = max(0.0, abs(close - prev_close) * 7_500.0 + rng.uniform(500.0, 5_000.0))
        session.add(
            SocialMarketCandle(
                market_symbol=oracle_print.market_symbol,
                timestamp_utc=cursor,
                interval="1m",
                open_usd=prev_close,
                high_usd=high,
                low_usd=low,
                close_usd=close,
                oracle_price_usd=oracle,
                volume_usd=volume,
                trade_count=max(1, int(volume / 2_000.0)),
                source="demo_generated",
            )
        )
        created += 1
        prev_close = close
        cursor += timedelta(minutes=1)
    session.flush()
    return created


def get_market_candles(
    session: Session,
    market_symbol: str,
    interval: str = "1m",
    max_bars: int = 500,
) -> list[dict[str, Any]]:
    interval = (interval or "1m").lower()
    rows = list(
        session.scalars(
            select(SocialMarketCandle)
            .where(SocialMarketCandle.market_symbol == market_symbol, SocialMarketCandle.interval == "1m")
            .order_by(SocialMarketCandle.timestamp_utc.asc())
            .limit(max(max_bars * 60, max_bars))
        )
    )
    if not rows:
        return []
    data = pd.DataFrame(
        [
            {
                "timestamp_utc": _floor_minute(r.timestamp_utc),
                "open": r.open_usd,
                "high": r.high_usd,
                "low": r.low_usd,
                "close": r.close_usd,
                "oracle": r.oracle_price_usd,
                "volume_usd": r.volume_usd,
            }
            for r in rows
        ]
    ).sort_values("timestamp_utc")
    if interval in {"1m", "1min"}:
        out = data.tail(max_bars)
    else:
        rule = RESAMPLE_RULES.get(interval)
        if rule is None:
            return []
        out = (
            data.set_index("timestamp_utc")
            .resample(rule, label="right", closed="right")
            .agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), oracle=("oracle", "last"), volume_usd=("volume_usd", "sum"))
            .dropna()
            .tail(max_bars)
            .reset_index()
        )
    return [
        {
            "time": int(pd.Timestamp(r["timestamp_utc"]).timestamp()),
            "open": float(r["open"]),
            "high": float(r["high"]),
            "low": float(r["low"]),
            "close": float(r["close"]),
            "oracle": float(r["oracle"]),
            "volume_usd": float(r.get("volume_usd", 0.0)),
        }
        for _, r in out.iterrows()
    ]
