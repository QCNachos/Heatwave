"""
Optional social-media oracle CSV for RAIN (Sophie Rain).
Same column contract as CLavicular CSV when present.

Snapshot uses **last row** (read-only “live latest”) — independent of CLAV sim clock.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from heatwave.config import get_rain_csv_path
from heatwave.data_loader import INTERVAL_HOURS, MarketRow, frame_to_candles, row_from_series


_rain_df: pd.DataFrame | None | bool = False  # False = not attempted load yet


def rain_csv_exists() -> bool:
    return get_rain_csv_path().exists()


def _load_rain_frame() -> pd.DataFrame | None:
    global _rain_df
    if _rain_df is not False:
        if _rain_df is None and get_rain_csv_path().exists():
            _rain_df = False
        else:
            return _rain_df if isinstance(_rain_df, pd.DataFrame) else None
    if _rain_df is not False:
        return _rain_df if isinstance(_rain_df, pd.DataFrame) else None
    path: Path = get_rain_csv_path()
    if not path.exists():
        _rain_df = None
        return None
    raw = pd.read_csv(path)
    raw["timestamp_utc"] = pd.to_datetime(raw["timestamp_utc"], utc=True)
    raw = raw.sort_values("timestamp_utc").reset_index(drop=True)
    _rain_df = raw
    return raw


def rain_oracle_ready() -> bool:
    df = _load_rain_frame()
    return df is not None and len(df) > 0


def rain_snapshot_row_index() -> int:
    """Fixed snapshot = last CSV row (MVP)."""
    df = _load_rain_frame()
    if df is None or df.empty:
        return 0
    return len(df) - 1


def rain_get_row_at_index(idx: int) -> MarketRow:
    df = _load_rain_frame()
    if df is None or df.empty:
        raise RuntimeError("RAIN oracle CSV not loaded")
    idx = max(0, min(int(idx), len(df) - 1))
    return row_from_series(df.iloc[idx])


def rain_change_24h_at_snapshot() -> float:
    df = _load_rain_frame()
    if df is None or df.empty:
        return 0.0
    idx = len(df) - 1
    prev_idx = max(0, idx - 24)
    cur = float(df.iloc[idx]["market_close_usd"])
    prev = float(df.iloc[prev_idx]["market_close_usd"])
    if prev == 0:
        return 0.0
    return (cur / prev) - 1.0


def rain_sparkline(points: int = 48) -> list[float]:
    df = _load_rain_frame()
    if df is None or df.empty:
        return []
    end_index = len(df) - 1
    start = max(0, end_index - points + 1)
    return [float(x) for x in df.iloc[start : end_index + 1]["market_close_usd"]]


def rain_get_candles_interval(interval: str, max_bars: int = 500) -> list[dict[str, Any]]:
    """OHLC ending at RAIN snapshot index (last row)."""
    df = _load_rain_frame()
    if df is None or df.empty:
        return []
    end_index = len(df) - 1
    interval = (interval or "1h").lower()
    step = INTERVAL_HOURS.get(interval, 1)
    need = max_bars * step
    start = max(0, end_index + 1 - need)
    sub = df.iloc[start : end_index + 1].reset_index(drop=True)
    return frame_to_candles(sub, interval, max_bars)
