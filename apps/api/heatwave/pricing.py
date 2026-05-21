from __future__ import annotations

import math


def get_oracle_price(row: dict) -> float:
    return float(row["fair_price_usd"])


def get_mark_price(row: dict) -> float:
    return float(row["market_close_usd"])


def compute_oracle_basis(mark_price: float, oracle_price: float) -> float:
    return (mark_price / oracle_price - 1.0) if oracle_price else 0.0


def execution_price(
    mark_price: float,
    oracle_price: float,
    side: str,
    notional_usd: float,
    available_liquidity_usd: float,
    long_open_interest_usd: float,
    short_open_interest_usd: float,
    max_open_interest_usd: float,
) -> float:
    side_sign = 1.0 if side.lower() == "long" else -1.0
    liq = max(available_liquidity_usd, 1.0)
    trade_impact = side_sign * 0.0025 * math.sqrt(notional_usd / liq)
    skew_impact = (
        side_sign * 0.0015 * ((long_open_interest_usd - short_open_interest_usd) / max_open_interest_usd)
        if max_open_interest_usd > 0
        else 0.0
    )
    base_spread = 0.0005
    return mark_price * (1.0 + side_sign * base_spread + trade_impact + skew_impact)


def funding_rate_8h(
    mark_price: float,
    oracle_price: float,
    long_open_interest_usd: float,
    short_open_interest_usd: float,
    max_open_interest_usd: float,
) -> float:
    basis = (mark_price / oracle_price - 1.0) if oracle_price else 0.0
    skew = (
        (long_open_interest_usd - short_open_interest_usd) / max_open_interest_usd
        if max_open_interest_usd > 0
        else 0.0
    )
    raw = 0.35 * basis + 0.15 * skew
    return max(-0.015, min(0.015, raw))


def hourly_funding_usd(notional_usd: float, funding_rate_8h_val: float) -> float:
    return notional_usd * funding_rate_8h_val / 8.0


def vault_impact_pct(
    notional_usd: float,
    available_liquidity_usd: float,
    long_open_interest_usd: float,
    short_open_interest_usd: float,
    max_open_interest_usd: float,
    side: str,
) -> float:
    """Display-only vault impact (trade_impact + skew_impact as decimal)."""
    side_sign = 1.0 if side.lower() == "long" else -1.0
    liq = max(available_liquidity_usd, 1.0)
    trade_impact = side_sign * 0.0025 * math.sqrt(notional_usd / liq)
    skew_impact = (
        side_sign * 0.0015 * ((long_open_interest_usd - short_open_interest_usd) / max_open_interest_usd)
        if max_open_interest_usd > 0
        else 0.0
    )
    return trade_impact + skew_impact
