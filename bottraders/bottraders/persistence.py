from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Generator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from heatwave.models import Base, BotEquitySnapshot, BotIdentity, BotTrade

from .config import get_config
from .wallet import pubkey_for


_engine = None
_SessionLocal = None


def engine():
    global _engine
    if _engine is None:
        url = get_config().database_url
        _engine = create_engine(
            url,
            connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
        )
        Base.metadata.create_all(bind=_engine)
    return _engine


def session_factory():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine())
    return _SessionLocal


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    session = session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def ensure_bot(name: str, strategy: str) -> BotIdentity:
    with session_scope() as session:
        bot = session.scalars(select(BotIdentity).where(BotIdentity.name == name)).first()
        if bot is None:
            bot = BotIdentity(
                name=name,
                strategy=strategy,
                pubkey=pubkey_for(name),
                created_at=datetime.now(timezone.utc),
            )
            session.add(bot)
            session.flush()
        session.expunge(bot)
        return bot


def latest_open_trade(session: Session, bot_id: int, symbol: str) -> BotTrade | None:
    return session.scalars(
        select(BotTrade)
        .where(
            BotTrade.bot_id == bot_id,
            BotTrade.market_symbol == symbol.upper(),
            BotTrade.action == "open",
        )
        .order_by(BotTrade.created_at.desc())
        .limit(1)
    ).first()


def record_trade(
    session: Session,
    bot_id: int,
    symbol: str,
    action: str,
    side: str | None,
    margin_usdc: float,
    leverage_bps: int,
    price_usd: float,
    pnl_usdc: float | None,
    position_pda: str,
    tx_signature: str,
) -> BotTrade:
    row = BotTrade(
        bot_id=bot_id,
        market_symbol=symbol.upper(),
        action=action,
        side=side,
        margin_usdc=margin_usdc,
        leverage_bps=leverage_bps,
        entry_or_exit_price_usd=price_usd,
        pnl_usdc=pnl_usdc,
        position_pda=position_pda,
        tx_signature=tx_signature,
        created_at=datetime.now(timezone.utc),
    )
    session.add(row)
    session.flush()
    return row


def record_equity(session: Session, bot_id: int, usdc_balance: float, open_value: float, realized_pnl: float) -> None:
    session.add(
        BotEquitySnapshot(
            bot_id=bot_id,
            captured_at=datetime.now(timezone.utc),
            usdc_balance=usdc_balance,
            open_position_value_usd=open_value,
            realized_pnl_usdc=realized_pnl,
        )
    )
