from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.config import FEE_RATE
from heatwave.data_loader import get_row_at_index
from heatwave.models import Position, RecentTrade, User, Wallet
from heatwave.pricing import execution_price, funding_rate_8h, hourly_funding_usd, vault_impact_pct
from heatwave.risk import liquidation_price
from heatwave.simulator import current_row_index
from heatwave.vault import VaultState, persist_vault, vault_from_db


def _demo_user(session: Session) -> User:
    u = session.scalars(select(User).where(User.external_id == "demo")).first()
    if u is None:
        raise RuntimeError("demo user missing; run seed")
    return u


def _mark_oracle(session: Session) -> tuple[float, float]:
    idx = current_row_index(session)
    row = get_row_at_index(idx)
    return row.market_close_usd, row.fair_price_usd


def position_pnl(size: float, entry: float, mark: float, side: str) -> tuple[float, float]:
    if side.lower() == "long":
        pnl = size * (mark - entry)
    else:
        pnl = size * (entry - mark)
    pct = (pnl / (size * entry)) * 100.0 if entry and size else 0.0
    return pnl, pct


def enrich_position(session: Session, p: Position) -> dict[str, Any]:
    mark, _oracle = _mark_oracle(session)
    pnl, pct = position_pnl(p.size_contracts, p.entry_price_usd, mark, p.side)
    return {
        "id": str(p.id),
        "userId": str(p.user_id),
        "marketSymbol": p.market_symbol,
        "side": p.side,
        "marginUsd": p.margin_usd,
        "leverage": p.leverage,
        "notionalUsd": p.notional_usd,
        "sizeContracts": p.size_contracts,
        "entryPriceUsd": p.entry_price_usd,
        "markPriceUsd": mark,
        "liquidationPriceUsd": p.liquidation_price_usd,
        "unrealizedPnlUsd": pnl,
        "unrealizedPnlPct": pct,
        "openedAt": p.opened_at.replace(tzinfo=timezone.utc).isoformat(),
        "status": p.status,
        "fundingPaidUsd": p.funding_paid_usd,
    }


def get_portfolio(session: Session) -> dict[str, Any]:
    user = _demo_user(session)
    wallet = session.get(Wallet, user.id)
    positions = session.scalars(
        select(Position).where(Position.user_id == user.id, Position.status == "open")
    ).all()
    return {
        "userId": str(user.id),
        "balanceUsd": wallet.balance_usd if wallet else 0.0,
        "positions": [enrich_position(session, p) for p in positions],
    }


def open_position(session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    from heatwave.onchain_perp import is_onchain_perp_symbol

    symbol = str(payload.get("marketSymbol", "")).upper()
    if is_onchain_perp_symbol(symbol):
        raise ValueError(f"{symbol} trades on-chain. Use the onchain perp ix from your wallet.")
    if symbol != "CLAV":
        raise ValueError("Only CLAV (paper) and RAIN (onchain) markets are tradeable.")

    side = str(payload.get("side", "long")).lower()
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")

    margin = float(payload.get("marginUsd", 0))
    leverage = float(payload.get("leverage", 1))
    order_type = str(payload.get("orderType", "market")).lower()
    if order_type != "market":
        raise ValueError("Only market orders supported in MVP")

    if margin <= 0 or leverage <= 0:
        raise ValueError("Invalid margin or leverage")

    user = _demo_user(session)
    wallet = session.get(Wallet, user.id)
    if wallet is None:
        raise RuntimeError("wallet missing")

    mark, oracle = _mark_oracle(session)
    vault = vault_from_db(session, symbol)
    notional = margin * leverage
    fee = FEE_RATE * notional
    total_required = margin + fee
    if wallet.balance_usd < total_required:
        raise ValueError("Insufficient balance")

    exec_px = execution_price(
        mark_price=mark,
        oracle_price=oracle,
        side=side,
        notional_usd=notional,
        available_liquidity_usd=vault.available_liquidity_usd,
        long_open_interest_usd=vault.long_open_interest_usd,
        short_open_interest_usd=vault.short_open_interest_usd,
        max_open_interest_usd=vault.max_open_interest_usd,
    )
    size = notional / exec_px if exec_px else 0.0
    liq = liquidation_price(exec_px, leverage, side)

    pos = Position(
        user_id=user.id,
        market_symbol=symbol,
        side=side,
        margin_usd=margin,
        leverage=leverage,
        notional_usd=notional,
        size_contracts=size,
        entry_price_usd=exec_px,
        liquidation_price_usd=liq,
        opened_at=datetime.now(timezone.utc),
        status="open",
        funding_paid_usd=0.0,
    )
    session.add(pos)
    wallet.balance_usd -= total_required

    if side == "long":
        vault.long_open_interest_usd += notional
    else:
        vault.short_open_interest_usd += notional
    persist_vault(session, vault)

    session.add(
        RecentTrade(
            market_symbol=symbol,
            side=side,
            price_usd=exec_px,
            size_contracts=size,
            created_at=datetime.now(timezone.utc),
        )
    )
    session.flush()
    return enrich_position(session, pos)


def close_position(session: Session, position_id: int) -> dict[str, Any]:
    user = _demo_user(session)
    wallet = session.get(Wallet, user.id)
    p = session.get(Position, position_id)
    if p is None or p.user_id != user.id:
        raise ValueError("Position not found")
    if p.status != "open":
        raise ValueError("Position not open")

    mark, _ = _mark_oracle(session)
    pnl, _ = position_pnl(p.size_contracts, p.entry_price_usd, mark, p.side)
    fee = FEE_RATE * p.notional_usd
    vault = vault_from_db(session, p.market_symbol)
    if p.side == "long":
        vault.long_open_interest_usd = max(0.0, vault.long_open_interest_usd - p.notional_usd)
    else:
        vault.short_open_interest_usd = max(0.0, vault.short_open_interest_usd - p.notional_usd)
    persist_vault(session, vault)

    if wallet:
        wallet.balance_usd += p.margin_usd + pnl - fee

    p.status = "closed"
    session.add(
        RecentTrade(
            market_symbol=p.market_symbol,
            side="short" if p.side == "long" else "long",
            price_usd=mark,
            size_contracts=p.size_contracts,
            created_at=datetime.now(timezone.utc),
        )
    )
    session.flush()
    return enrich_position(session, p)


def close_all(session: Session) -> list[dict[str, Any]]:
    user = _demo_user(session)
    open_ids = session.scalars(
        select(Position.id).where(Position.user_id == user.id, Position.status == "open")
    ).all()
    out: list[dict[str, Any]] = []
    for pid in open_ids:
        out.append(close_position(session, int(pid)))
    return out


def preview_trade(session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Optional helper for trade panel estimates (also computable client-side)."""
    symbol = str(payload.get("marketSymbol", "CLAV")).upper()
    side = str(payload.get("side", "long")).lower()
    margin = float(payload.get("marginUsd", 0))
    leverage = float(payload.get("leverage", 1))
    mark, oracle = _mark_oracle(session)
    vault = vault_from_db(session, symbol)
    notional = margin * leverage
    exec_px = execution_price(
        mark_price=mark,
        oracle_price=oracle,
        side=side,
        notional_usd=notional,
        available_liquidity_usd=vault.available_liquidity_usd,
        long_open_interest_usd=vault.long_open_interest_usd,
        short_open_interest_usd=vault.short_open_interest_usd,
        max_open_interest_usd=vault.max_open_interest_usd,
    )
    size = notional / exec_px if exec_px else 0.0
    fr = funding_rate_8h(
        mark, oracle, vault.long_open_interest_usd, vault.short_open_interest_usd, vault.max_open_interest_usd
    )
    return {
        "executionPriceUsd": exec_px,
        "sizeContracts": size,
        "notionalUsd": notional,
        "liquidationPriceUsd": liquidation_price(exec_px, leverage, side),
        "estFeesUsd": FEE_RATE * notional,
        "estSlippagePct": 0.05,
        "oracleBasis": (mark / oracle - 1.0) if oracle else 0.0,
        "vaultImpactPct": 100.0
        * vault_impact_pct(
            notional,
            vault.available_liquidity_usd,
            vault.long_open_interest_usd,
            vault.short_open_interest_usd,
            vault.max_open_interest_usd,
            side,
        ),
        "fundingRate8h": fr,
        "hourlyFundingUsd": hourly_funding_usd(notional, fr),
        "viaVault": True,
    }
