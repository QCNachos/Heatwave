from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), default="Demo")
    privy_user_id: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    wallet_pubkey: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    wallet: Mapped["Wallet"] = relationship(back_populates="user", uselist=False)
    positions: Mapped[list["Position"]] = relationship(back_populates="user")


class Wallet(Base):
    __tablename__ = "wallets"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    balance_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    user: Mapped["User"] = relationship(back_populates="wallet")


class MarketVault(Base):
    __tablename__ = "market_vaults"

    market_symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    vault_tvl_usd: Mapped[float] = mapped_column(Float, nullable=False)
    available_liquidity_usd: Mapped[float] = mapped_column(Float, nullable=False)
    insurance_fund_usd: Mapped[float] = mapped_column(Float, nullable=False)
    max_open_interest_usd: Mapped[float] = mapped_column(Float, nullable=False)
    long_open_interest_usd: Mapped[float] = mapped_column(Float, nullable=False)
    short_open_interest_usd: Mapped[float] = mapped_column(Float, nullable=False)


class SimState(Base):
    __tablename__ = "sim_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    current_timestamp_utc: Mapped[str] = mapped_column(Text, nullable=False)
    current_row_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    margin_usd: Mapped[float] = mapped_column(Float, nullable=False)
    leverage: Mapped[float] = mapped_column(Float, nullable=False)
    notional_usd: Mapped[float] = mapped_column(Float, nullable=False)
    size_contracts: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    liquidation_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    funding_paid_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    user: Mapped["User"] = relationship(back_populates="positions")


class RecentTrade(Base):
    __tablename__ = "recent_trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    size_contracts: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class SocialOracleSnapshot(Base):
    __tablename__ = "social_oracle_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    instagram_status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_configured")
    x_status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_configured")
    tiktok_status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_configured")
    youtube_status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_configured")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fair_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    mark_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    level_score: Mapped[float] = mapped_column(Float, nullable=False)
    momentum_score: Mapped[float] = mapped_column(Float, nullable=False)
    normalized_popularity_score: Mapped[float] = mapped_column(Float, nullable=False)
    followers_total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    engagement_1h: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    tx_signature: Mapped[str | None] = mapped_column(String(96), nullable=True, default=None)
    tx_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default=None)
    tx_error: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    tx_retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tx_next_retry_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None)


class SocialRawSnapshot(Base):
    __tablename__ = "social_raw_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_configured")
    followers: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    posts_15m: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    likes_15m: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    comments_15m: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    mentions_15m: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    engagement_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")


class SocialMarketCandle(Base):
    __tablename__ = "social_market_candles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    interval: Mapped[str] = mapped_column(String(16), nullable=False, default="1m")
    open_usd: Mapped[float] = mapped_column(Float, nullable=False)
    high_usd: Mapped[float] = mapped_column(Float, nullable=False)
    low_usd: Mapped[float] = mapped_column(Float, nullable=False)
    close_usd: Mapped[float] = mapped_column(Float, nullable=False)
    oracle_price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    volume_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    trade_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="demo_generated")


class SocialPostObservation(Base):
    __tablename__ = "social_post_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    post_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    likes: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    comments: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    views: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    retweets: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")


class SocialBudgetUsage(Base):
    __tablename__ = "social_budget_usage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    day_utc: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class BotIdentity(Base):
    __tablename__ = "bot_identities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    strategy: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    pubkey: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    trades: Mapped[list["BotTrade"]] = relationship(back_populates="bot")
    equity_snapshots: Mapped[list["BotEquitySnapshot"]] = relationship(back_populates="bot")


class BotTrade(Base):
    __tablename__ = "bot_trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bot_identities.id"), nullable=False, index=True)
    market_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str | None] = mapped_column(String(8), nullable=True)
    margin_usdc: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    leverage_bps: Mapped[int] = mapped_column(Integer, nullable=False, default=10_000)
    entry_or_exit_price_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pnl_usdc: Mapped[float | None] = mapped_column(Float, nullable=True)
    position_pda: Mapped[str] = mapped_column(String(64), nullable=False, index=True, default="")
    tx_signature: Mapped[str] = mapped_column(String(96), nullable=False, index=True, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    bot: Mapped["BotIdentity"] = relationship(back_populates="trades")


class BotEquitySnapshot(Base):
    __tablename__ = "bot_equity_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bot_identities.id"), nullable=False, index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    usdc_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    open_position_value_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    realized_pnl_usdc: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    bot: Mapped["BotIdentity"] = relationship(back_populates="equity_snapshots")
