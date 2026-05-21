from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from heatwave.config import DEFAULT_SIM_TIMESTAMP_UTC, get_csv_path


@dataclass
class MarketRow:
    timestamp_utc: pd.Timestamp
    fair_price_usd: float
    market_open_usd: float
    market_high_usd: float
    market_low_usd: float
    market_close_usd: float
    oracle_basis_pct: float
    market_volume_usd: float
    market_volume_contracts: float
    trade_count_1h: float
    open_interest_usd: float
    level_score: float
    momentum_score: float
    normalized_popularity_score: float
    event_regime: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp_utc": self.timestamp_utc.isoformat(),
            "oracle_price_usd": self.fair_price_usd,
            "mark_price_usd": self.market_close_usd,
            "market_open_usd": self.market_open_usd,
            "market_high_usd": self.market_high_usd,
            "market_low_usd": self.market_low_usd,
            "market_close_usd": self.market_close_usd,
            "oracle_basis_pct": self.oracle_basis_pct,
            "oracle_basis": (self.market_close_usd / self.fair_price_usd - 1.0)
            if self.fair_price_usd
            else 0.0,
            "market_volume_usd": self.market_volume_usd,
            "market_volume_contracts": self.market_volume_contracts,
            "trade_count_1h": self.trade_count_1h,
            "open_interest_usd": self.open_interest_usd,
            "level_score": self.level_score,
            "momentum_score": self.momentum_score,
            "normalized_popularity_score": self.normalized_popularity_score,
            "event_regime": self.event_regime,
        }


_df: pd.DataFrame | None = None


def _load_frame() -> pd.DataFrame:
    global _df
    if _df is not None:
        return _df
    path: Path = get_csv_path()
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")
    raw = pd.read_csv(path)
    raw["timestamp_utc"] = pd.to_datetime(raw["timestamp_utc"], utc=True)
    raw = raw.sort_values("timestamp_utc").reset_index(drop=True)
    _df = raw
    return _df


def row_from_series(s: pd.Series) -> MarketRow:
    return MarketRow(
        timestamp_utc=pd.Timestamp(s["timestamp_utc"]),
        fair_price_usd=float(s["fair_price_usd"]),
        market_open_usd=float(s["market_open_usd"]),
        market_high_usd=float(s["market_high_usd"]),
        market_low_usd=float(s["market_low_usd"]),
        market_close_usd=float(s["market_close_usd"]),
        oracle_basis_pct=float(s["oracle_basis_pct"]),
        market_volume_usd=float(s["market_volume_usd"]),
        market_volume_contracts=float(s["market_volume_contracts"]),
        trade_count_1h=float(s["trade_count_1h"]),
        open_interest_usd=float(s["open_interest_usd"]),
        level_score=float(s["level_score"]),
        momentum_score=float(s["momentum_score"]),
        normalized_popularity_score=float(s["normalized_popularity_score"]),
        event_regime=str(s["event_regime"]),
    )


def get_row_at_index(idx: int) -> MarketRow:
    df = _load_frame()
    idx = max(0, min(int(idx), len(df) - 1))
    return row_from_series(df.iloc[idx])


def default_row_index() -> int:
    df = _load_frame()
    target = pd.Timestamp(DEFAULT_SIM_TIMESTAMP_UTC)
    ts = df["timestamp_utc"]
    pos = int(ts.searchsorted(target))
    if pos >= len(df):
        return len(df) - 1
    if pos > 0:
        prev_diff = abs((ts.iloc[pos - 1] - target).total_seconds())
        curr_diff = abs((ts.iloc[pos] - target).total_seconds())
        if prev_diff < curr_diff:
            return pos - 1
    return pos


def get_candles(end_index: int, limit: int = 500) -> list[dict[str, Any]]:
    """Raw 1h candles ending at end_index (inclusive)."""
    return get_candles_interval(end_index, "1h", max_bars=limit)


INTERVAL_HOURS = {"1m": 1, "1min": 1, "5m": 1, "15m": 1, "1h": 1, "4h": 4, "1d": 24, "1w": 168, "1mo": 720}
RESAMPLE_RULES = {"1h": None, "4h": "4h", "1d": "1D", "1w": "1W", "1mo": "ME"}
MINUTE_INTERVALS = {"1m", "1min", "5m", "15m"}
MINUTE_RESAMPLE_RULES = {"5m": "5min", "15m": "15min"}


def get_candles_interval(end_index: int, interval: str, max_bars: int = 500) -> list[dict[str, Any]]:
    """Resample hourly CSV OHLC into calendar-aware 1h / 4h / 1d / 1w / 1mo bars."""
    interval = (interval or "1h").lower()
    df = _load_frame()
    end_index = max(0, min(int(end_index), len(df) - 1))
    step = INTERVAL_HOURS.get(interval, 1)
    start = max(0, end_index + 1 - (max_bars * step))
    sub = df.iloc[start : end_index + 1].reset_index(drop=True)
    return frame_to_candles(sub, interval, max_bars)


def _demo_minute_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Expand hourly replay OHLC into deterministic 1-minute demo candles."""
    rows: list[dict[str, Any]] = []
    for _, s in df.iterrows():
        ts = pd.Timestamp(s["timestamp_utc"])
        hour_open = float(s["market_open_usd"])
        hour_high = float(s["market_high_usd"])
        hour_low = float(s["market_low_usd"])
        hour_close = float(s["market_close_usd"])
        oracle = float(s["fair_price_usd"])
        volume = float(s.get("market_volume_usd", 0.0))
        seed = int(ts.timestamp()) % 2**32
        rng = random.Random(seed)
        prev_close = hour_open
        for minute in range(60):
            frac = (minute + 1) / 60.0
            base = hour_open + (hour_close - hour_open) * frac
            wave = math.sin(frac * math.pi) * (hour_high - hour_low) * 0.08
            noise = rng.uniform(-0.0008, 0.0008) * max(hour_close, 1.0)
            close = min(hour_high, max(hour_low, base + wave + noise))
            open_ = prev_close
            high = min(hour_high, max(open_, close) * (1.0 + rng.uniform(0.0, 0.0007)))
            low = max(hour_low, min(open_, close) * (1.0 - rng.uniform(0.0, 0.0007)))
            rows.append(
                {
                    "timestamp_utc": ts + pd.Timedelta(minutes=minute),
                    "market_open_usd": open_,
                    "market_high_usd": max(high, open_, close),
                    "market_low_usd": min(low, open_, close),
                    "market_close_usd": close,
                    "fair_price_usd": oracle,
                    "market_volume_usd": volume / 60.0,
                }
            )
            prev_close = close
    return pd.DataFrame(rows)


def frame_to_candles(df: pd.DataFrame, interval: str, max_bars: int = 500) -> list[dict[str, Any]]:
    """Convert CLAV-compatible hourly frame to chart candles with UTC resampling."""
    if df.empty:
        return []
    interval = (interval or "1h").lower()
    if interval in MINUTE_INTERVALS:
        minute_df = _demo_minute_frame(df)
        if minute_df.empty:
            return []
        if interval in {"1m", "1min"}:
            rows = minute_df.tail(max_bars)
            return [
                {
                    "time": int(pd.Timestamp(s["timestamp_utc"]).timestamp()),
                    "open": float(s["market_open_usd"]),
                    "high": float(s["market_high_usd"]),
                    "low": float(s["market_low_usd"]),
                    "close": float(s["market_close_usd"]),
                    "oracle": float(s["fair_price_usd"]),
                    "volume_usd": float(s.get("market_volume_usd", 0.0)),
                }
                for _, s in rows.iterrows()
            ]
        rule = MINUTE_RESAMPLE_RULES[interval]
        resampled_min = (
            minute_df.set_index("timestamp_utc")
            .resample(rule, label="right", closed="right")
            .agg(
                market_open_usd=("market_open_usd", "first"),
                market_high_usd=("market_high_usd", "max"),
                market_low_usd=("market_low_usd", "min"),
                market_close_usd=("market_close_usd", "last"),
                fair_price_usd=("fair_price_usd", "last"),
                market_volume_usd=("market_volume_usd", "sum"),
            )
            .dropna()
            .tail(max_bars)
            .reset_index()
        )
        return [
            {
                "time": int(pd.Timestamp(s["timestamp_utc"]).timestamp()),
                "open": float(s["market_open_usd"]),
                "high": float(s["market_high_usd"]),
                "low": float(s["market_low_usd"]),
                "close": float(s["market_close_usd"]),
                "oracle": float(s["fair_price_usd"]),
                "volume_usd": float(s.get("market_volume_usd", 0.0)),
            }
            for _, s in resampled_min.iterrows()
        ]
    rule = RESAMPLE_RULES.get(interval)
    sub = df.copy()
    sub["timestamp_utc"] = pd.to_datetime(sub["timestamp_utc"], utc=True)
    sub = sub.sort_values("timestamp_utc")

    if rule is None:
        rows = sub.tail(max_bars)
        return [
            {
                "time": int(pd.Timestamp(s["timestamp_utc"]).timestamp()),
                "open": float(s["market_open_usd"]),
                "high": float(s["market_high_usd"]),
                "low": float(s["market_low_usd"]),
                "close": float(s["market_close_usd"]),
                "oracle": float(s["fair_price_usd"]),
            }
            for _, s in rows.iterrows()
        ]

    resampled = (
        sub.set_index("timestamp_utc")
        .resample(rule, label="right", closed="right")
        .agg(
            market_open_usd=("market_open_usd", "first"),
            market_high_usd=("market_high_usd", "max"),
            market_low_usd=("market_low_usd", "min"),
            market_close_usd=("market_close_usd", "last"),
            fair_price_usd=("fair_price_usd", "last"),
        )
        .dropna()
        .tail(max_bars)
        .reset_index()
    )

    return [
        {
            "time": int(pd.Timestamp(s["timestamp_utc"]).timestamp()),
            "open": float(s["market_open_usd"]),
            "high": float(s["market_high_usd"]),
            "low": float(s["market_low_usd"]),
            "close": float(s["market_close_usd"]),
            "oracle": float(s["fair_price_usd"]),
        }
        for _, s in resampled.iterrows()
    ]


def change_24h_at_index(idx: int) -> float:
    """Return fractional 24h change in mark (close) vs ~24h prior close."""
    df = _load_frame()
    idx = max(0, min(int(idx), len(df) - 1))
    prev_idx = max(0, idx - 24)
    cur = float(df.iloc[idx]["market_close_usd"])
    prev = float(df.iloc[prev_idx]["market_close_usd"])
    if prev == 0:
        return 0.0
    return (cur / prev) - 1.0


def sparkline_closes(end_index: int, points: int = 48) -> list[float]:
    df = _load_frame()
    end_index = max(0, min(int(end_index), len(df) - 1))
    start = max(0, end_index - points + 1)
    return [float(x) for x in df.iloc[start : end_index + 1]["market_close_usd"]]


def total_rows() -> int:
    return len(_load_frame())
