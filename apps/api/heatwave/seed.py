from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.data_loader import default_row_index, get_row_at_index
from heatwave.db import get_engine
from heatwave.models import Base, MarketVault, SimState, User, Wallet


def init_db() -> None:
    Base.metadata.create_all(bind=get_engine())


def migrate_schema() -> None:
    """Add columns introduced after first deploy (SQLite-safe)."""
    engine = get_engine()
    if engine.dialect.name != "sqlite":
        return
    with engine.connect() as conn:
        cols = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(users)").fetchall()}
        if "privy_user_id" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN privy_user_id VARCHAR(128)")
        if "wallet_pubkey" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN wallet_pubkey VARCHAR(64)")
        if "last_seen_at" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN last_seen_at DATETIME")
        snap_cols = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(social_oracle_snapshots)").fetchall()}
        if "tx_retry_count" not in snap_cols:
            conn.exec_driver_sql("ALTER TABLE social_oracle_snapshots ADD COLUMN tx_retry_count INTEGER DEFAULT 0")
        if "tx_next_retry_at" not in snap_cols:
            conn.exec_driver_sql("ALTER TABLE social_oracle_snapshots ADD COLUMN tx_next_retry_at DATETIME")
        conn.commit()


def seed_if_empty(session: Session) -> None:
    if session.scalars(select(User).where(User.external_id == "demo")).first():
        return
    user = User(external_id="demo", display_name="JD")
    session.add(user)
    session.flush()
    session.add(Wallet(user_id=user.id, balance_usd=4382.61))
    session.add(
        MarketVault(
            market_symbol="CLAV",
            vault_tvl_usd=18_740_000.0,
            available_liquidity_usd=7_280_000.0,
            insurance_fund_usd=1_280_000.0,
            max_open_interest_usd=25_000_000.0,
            long_open_interest_usd=7_750_000.0,
            short_open_interest_usd=4_700_000.0,
        )
    )
    idx = default_row_index()
    mr = get_row_at_index(idx)
    session.add(
        SimState(
            id=1,
            current_timestamp_utc=mr.timestamp_utc.isoformat(),
            current_row_index=idx,
        )
    )
