from __future__ import annotations

from dataclasses import dataclass
from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.models import BotTrade, SocialMarketCandle

from .config import get_config
from .oracle_reader import latest_market, latest_oracle


@dataclass(frozen=True)
class OpenPosition:
    position_pda: str
    side: str
    margin_usdc: float
    leverage_bps: int
    entry_price_usd: float


def recent_marks(session: Session, symbol: str, limit: int = 96) -> list[tuple[int, float]]:
    rows = list(
        session.scalars(
            select(SocialMarketCandle)
            .where(SocialMarketCandle.market_symbol == symbol.upper())
            .order_by(SocialMarketCandle.timestamp_utc.desc())
            .limit(limit)
        )
    )
    out = []
    for row in reversed(rows):
        ts = row.timestamp_utc.replace(tzinfo=timezone.utc)
        out.append((int(ts.timestamp()), float(row.close_usd)))
    return out


def open_position_for(session: Session, bot_id: int, symbol: str) -> OpenPosition | None:
    rows = list(
        session.scalars(
            select(BotTrade)
            .where(BotTrade.bot_id == bot_id, BotTrade.market_symbol == symbol.upper())
            .order_by(BotTrade.created_at.asc())
        )
    )
    open_by_pda: dict[str, BotTrade] = {}
    for row in rows:
        if row.action == "open":
            open_by_pda[row.position_pda] = row
        elif row.action in {"close", "liquidate"}:
            open_by_pda.pop(row.position_pda, None)
    if not open_by_pda:
        return None
    row = list(open_by_pda.values())[-1]
    return OpenPosition(
        position_pda=row.position_pda,
        side=row.side or "long",
        margin_usdc=row.margin_usdc,
        leverage_bps=row.leverage_bps,
        entry_price_usd=row.entry_or_exit_price_usd,
    )


def all_open_positions(session: Session, symbol: str) -> list[OpenPosition]:
    rows = list(
        session.scalars(
            select(BotTrade)
            .where(BotTrade.market_symbol == symbol.upper())
            .order_by(BotTrade.created_at.asc())
        )
    )
    open_by_pda: dict[str, BotTrade] = {}
    for row in rows:
        if row.action == "open":
            open_by_pda[row.position_pda] = row
        elif row.action in {"close", "liquidate"}:
            open_by_pda.pop(row.position_pda, None)
    return [
        OpenPosition(
            position_pda=row.position_pda,
            side=row.side or "long",
            margin_usdc=row.margin_usdc,
            leverage_bps=row.leverage_bps,
            entry_price_usd=row.entry_or_exit_price_usd,
        )
        for row in open_by_pda.values()
    ]


def aggregate_open_interest(session: Session, symbol: str) -> tuple[float, float]:
    rows = list(
        session.scalars(
            select(BotTrade)
            .where(BotTrade.market_symbol == symbol.upper())
            .order_by(BotTrade.created_at.asc())
        )
    )
    open_by_pda: dict[str, BotTrade] = {}
    for row in rows:
        if row.action == "open":
            open_by_pda[row.position_pda] = row
        elif row.action in {"close", "liquidate"}:
            open_by_pda.pop(row.position_pda, None)
    long_oi = sum(t.margin_usdc * (t.leverage_bps / 10_000.0) for t in open_by_pda.values() if t.side == "long")
    short_oi = sum(t.margin_usdc * (t.leverage_bps / 10_000.0) for t in open_by_pda.values() if t.side == "short")
    return long_oi, short_oi


def build_state(session: Session, bot_id: int):
    from .strategies.base import MarketState

    cfg = get_config()
    symbol = cfg.market_symbol
    market = latest_market(symbol)
    oracle = latest_oracle(symbol)
    mark = float(market.get("markPriceUsd") or oracle.get("markPriceUsd") or oracle.get("fairPriceUsd") or 100.0)
    oracle_price = float(market.get("oraclePriceUsd") or oracle.get("fairPriceUsd") or mark)
    long_oi, short_oi = aggregate_open_interest(session, symbol)
    return MarketState(
        symbol=symbol,
        mark_price_usd=mark,
        oracle_price_usd=oracle_price,
        funding_rate_8h=float(market.get("fundingRate8h") or 0.0),
        long_oi=long_oi,
        short_oi=short_oi,
        recent_marks=recent_marks(session, symbol),
        open_position=open_position_for(session, bot_id, symbol),
        all_open_positions=all_open_positions(session, symbol),
    )
