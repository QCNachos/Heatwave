from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.config import get_creator_daily_budget
from heatwave.models import SocialBudgetUsage


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _row(session: Session, symbol: str, platform: str, provider: str) -> SocialBudgetUsage:
    sym = symbol.upper()
    day = _today()
    row = session.scalars(
        select(SocialBudgetUsage)
        .where(
            SocialBudgetUsage.market_symbol == sym,
            SocialBudgetUsage.platform == platform,
            SocialBudgetUsage.provider == provider,
            SocialBudgetUsage.day_utc == day,
        )
        .limit(1)
    ).first()
    if row is None:
        row = SocialBudgetUsage(
            market_symbol=sym,
            platform=platform,
            provider=provider,
            day_utc=day,
            requests=0,
        )
        session.add(row)
        session.flush()
    return row


def has_budget(session: Session, symbol: str, platform: str, provider: str) -> bool:
    cap = get_creator_daily_budget(provider)
    if cap <= 0:
        return True
    used = _row(session, symbol, platform, provider).requests
    return used < cap


def consume(session: Session, symbol: str, platform: str, provider: str, n: int = 1) -> int:
    row = _row(session, symbol, platform, provider)
    row.requests = (row.requests or 0) + n
    session.flush()
    return row.requests


def usage_summary(session: Session, symbol: str) -> dict[str, int]:
    sym = symbol.upper()
    day = _today()
    rows = list(
        session.scalars(
            select(SocialBudgetUsage).where(
                SocialBudgetUsage.market_symbol == sym,
                SocialBudgetUsage.day_utc == day,
            )
        )
    )
    return {f"{r.platform}:{r.provider}": r.requests for r in rows}
