from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable

import pandas as pd

from heatwave.config import get_oracle_mode
from heatwave.data_loader import MarketRow
from heatwave.pricing import compute_oracle_basis

LEVEL_WEIGHT = 0.6666
MOMENTUM_WEIGHT = 0.3333
SMOOTHING_LAMBDA = 0.10
PRICE_SCALE = 0.0115
PRICE_EXPONENT = 2.55
LEVEL_POWER_MEAN_P = 1.8
MOMENTUM_POWER_MEAN_P = 1.7


@dataclass
class OracleSnapshot:
    symbol: str
    timestamp_utc: str
    oracle_price_usd: float
    mark_price_usd: float
    oracle_basis_pct: float
    level_score: float
    momentum_score: float
    normalized_popularity_score: float
    anomaly_risk_score: float
    confidence_score: float
    methodology_version: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def power_mean(values: Iterable[float], weights: Iterable[float], p: float) -> float:
    pairs = [(max(float(v), 0.0), max(float(w), 0.0)) for v, w in zip(values, weights)]
    denom = sum(w for _v, w in pairs)
    if denom <= 0:
        return 0.0
    if p == 0:
        logs = [w * math.log(max(v, 1e-9)) for v, w in pairs]
        return math.exp(sum(logs) / denom)
    return (sum(w * (v**p) for v, w in pairs) / denom) ** (1.0 / p)


def _num(row: dict[str, Any], key: str, default: float = 0.0) -> float:
    val = row.get(key, default)
    if val is None:
        return default
    try:
        if pd.isna(val):
            return default
    except TypeError:
        pass
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _norm_log(value: float, reference: float) -> float:
    return clamp(100.0 * math.log10(max(value, 1.0)) / math.log10(max(reference, 10.0)), 1.0, 100.0)


def _norm_ratio(value: float, reference: float) -> float:
    return clamp(100.0 * value / max(reference, 1e-9), 1.0, 100.0)


def _platform_level(row: dict[str, Any], prefix: str, size_key: str, reach_key: str, posts_key: str) -> float:
    size = _norm_log(_num(row, size_key), 10_000_000.0)
    engagement = _norm_ratio(_num(row, f"{prefix}_engagement_rate_24h_avg", _num(row, f"{prefix}_engagement_rate")), 0.08)
    reach = _norm_ratio(_num(row, reach_key), 1_000_000.0)
    consistency = _norm_ratio(_num(row, posts_key), 2.0)
    return 0.30 * size + 0.25 * engagement + 0.25 * reach + 0.20 * consistency


def compute_level_score(row: dict[str, Any], history_df: pd.DataFrame | None = None) -> float:
    del history_df
    scores = [
        _platform_level(row, "instagram", "instagram_followers", "instagram_impressions_1h_24h_avg", "instagram_posts_1h_24h_avg"),
        _platform_level(row, "x", "x_followers", "x_impressions_1h_24h_avg", "x_posts_1h_24h_avg"),
        _platform_level(row, "tiktok", "tiktok_followers", "tiktok_views_1h_24h_avg", "tiktok_posts_1h_24h_avg"),
        _platform_level(row, "youtube", "youtube_subscribers", "youtube_views_1h_24h_avg", "youtube_uploads_1h_24h_avg"),
    ]
    raw = power_mean(scores, [0.30, 0.15, 0.30, 0.25], LEVEL_POWER_MEAN_P)
    strong_count = sum(1 for score in scores if score > 60.0)
    bonus = 1.0 + 0.12 * max(strong_count - 1, 0) / 3.0
    anomaly = _num(row, "anomaly_risk_score", 0.0)
    integrity = 1.0 - clamp(anomaly / 100.0, 0.0, 0.30)
    return clamp(raw * bonus * integrity, 1.0, 100.0)


def _platform_momentum(row: dict[str, Any], prefix: str, growth_key: str, reach_key: str) -> float:
    growth = _norm_ratio(_num(row, growth_key), 25_000.0)
    engagement = _norm_ratio(_num(row, f"{prefix}_engagement_rate_24h_avg", _num(row, f"{prefix}_engagement_rate")), 0.08)
    reach = _norm_ratio(_num(row, reach_key), 1_000_000.0)
    attention = _norm_ratio(
        _num(row, "google_trends_score_24h_avg", _num(row, "google_trends_score"))
        + _num(row, "brand_mentions_1h_24h_avg", _num(row, "brand_mentions_1h")),
        200.0,
    )
    acceleration = growth
    return 0.25 * growth + 0.25 * engagement + 0.25 * reach + 0.15 * attention + 0.10 * acceleration


def compute_momentum_score(row: dict[str, Any], history_df: pd.DataFrame | None = None) -> float:
    del history_df
    scores = [
        _platform_momentum(row, "instagram", "instagram_new_followers_1h_24h_avg", "instagram_impressions_1h_24h_avg"),
        _platform_momentum(row, "x", "x_new_followers_1h_24h_avg", "x_impressions_1h_24h_avg"),
        _platform_momentum(row, "tiktok", "tiktok_new_followers_1h_24h_avg", "tiktok_views_1h_24h_avg"),
        _platform_momentum(row, "youtube", "youtube_new_subscribers_1h_24h_avg", "youtube_views_1h_24h_avg"),
    ]
    raw = power_mean(scores, [0.30, 0.15, 0.35, 0.20], MOMENTUM_POWER_MEAN_P)
    anomaly = _num(row, "anomaly_risk_score", 0.0)
    integrity = 1.0 - clamp(anomaly / 180.0, 0.0, 0.20)
    return clamp(raw * integrity, 1.0, 100.0)


def compute_normalized_popularity_score(
    level_score: float, momentum_score: float, previous_score: float | None = None
) -> float:
    raw = LEVEL_WEIGHT * level_score + MOMENTUM_WEIGHT * momentum_score
    if previous_score is not None:
        raw = SMOOTHING_LAMBDA * raw + (1.0 - SMOOTHING_LAMBDA) * previous_score
    return clamp(raw, 1.0, 100.0)


def compute_fair_price(
    normalized_popularity_score: float,
    price_scale: float = PRICE_SCALE,
    price_exponent: float = PRICE_EXPONENT,
) -> float:
    return float(price_scale * (max(normalized_popularity_score, 0.0) ** price_exponent))


def get_oracle_snapshot_from_row(symbol: str, row: dict[str, Any], mode: str | None = None) -> OracleSnapshot:
    mode = (mode or get_oracle_mode()).lower()
    if mode == "recompute":
        level = compute_level_score(row)
        momentum = compute_momentum_score(row)
        normalized = compute_normalized_popularity_score(level, momentum, _num(row, "normalized_popularity_score", 0.0))
        oracle = compute_fair_price(normalized)
        methodology = "v0.1-recompute"
    else:
        level = _num(row, "level_score", 0.0)
        momentum = _num(row, "momentum_score", 0.0)
        normalized = _num(row, "normalized_popularity_score", compute_normalized_popularity_score(level, momentum))
        oracle = _num(row, "fair_price_usd", _num(row, "oracle_price_usd"))
        methodology = "v0.1-replay"
    mark = _num(row, "market_close_usd", _num(row, "mark_price_usd", oracle))
    anomaly = _num(row, "anomaly_risk_score", 0.0)
    confidence = clamp(100.0 - anomaly, 0.0, 100.0)
    return OracleSnapshot(
        symbol=symbol.upper(),
        timestamp_utc=str(row.get("timestamp_utc", "")),
        oracle_price_usd=oracle,
        mark_price_usd=mark,
        oracle_basis_pct=compute_oracle_basis(mark, oracle) * 100.0,
        level_score=level,
        momentum_score=momentum,
        normalized_popularity_score=normalized,
        anomaly_risk_score=anomaly,
        confidence_score=confidence,
        methodology_version=methodology,
    )


def latest_payload(row: MarketRow) -> dict:
    d = row.to_dict()
    snapshot = get_oracle_snapshot_from_row(
        "CLAV",
        {
            **d,
            "fair_price_usd": d["oracle_price_usd"],
            "market_close_usd": d["mark_price_usd"],
        },
    ).to_dict()
    snapshot.update(
        {
            "timestamp_utc": d["timestamp_utc"],
            "fair_price_usd": snapshot["oracle_price_usd"],
            "event_regime": d["event_regime"],
        }
    )
    return snapshot


def methodology_payload() -> dict[str, Any]:
    return {
        "methodologyVersion": "v0.1",
        "runtimeOracleMode": get_oracle_mode(),
        "levelWeight": LEVEL_WEIGHT,
        "momentumWeight": MOMENTUM_WEIGHT,
        "levelPowerMeanP": LEVEL_POWER_MEAN_P,
        "momentumPowerMeanP": MOMENTUM_POWER_MEAN_P,
        "smoothingLambda": SMOOTHING_LAMBDA,
        "priceScale": PRICE_SCALE,
        "priceExponent": PRICE_EXPONENT,
        "notes": [
            "Replay mode uses fair_price_usd from CSV.",
            "Recompute mode calculates creator popularity from raw and rolling social metrics.",
            "Mark price is tradable vault price and may deviate from oracle fair value.",
        ],
    }
