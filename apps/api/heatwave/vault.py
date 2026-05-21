from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from heatwave.models import MarketVault


@dataclass
class VaultState:
    market_symbol: str
    vault_tvl_usd: float
    available_liquidity_usd: float
    insurance_fund_usd: float
    max_open_interest_usd: float
    long_open_interest_usd: float
    short_open_interest_usd: float

    @property
    def utilization_pct(self) -> float:
        total = self.long_open_interest_usd + self.short_open_interest_usd
        if self.max_open_interest_usd <= 0:
            return 0.0
        return 100.0 * total / self.max_open_interest_usd

    @property
    def long_short_skew_pct(self) -> float:
        total = self.long_open_interest_usd + self.short_open_interest_usd
        if total <= 0:
            return 50.0
        return 100.0 * self.long_open_interest_usd / total

    def to_dict(self) -> dict[str, Any]:
        return {
            "marketSymbol": self.market_symbol,
            "vaultTvlUsd": self.vault_tvl_usd,
            "availableLiquidityUsd": self.available_liquidity_usd,
            "insuranceFundUsd": self.insurance_fund_usd,
            "maxOpenInterestUsd": self.max_open_interest_usd,
            "longOpenInterestUsd": self.long_open_interest_usd,
            "shortOpenInterestUsd": self.short_open_interest_usd,
            "utilizationPct": self.utilization_pct,
            "longShortSkewPct": self.long_short_skew_pct,
        }


def vault_from_db(session: Session, symbol: str) -> VaultState:
    row = session.get(MarketVault, symbol.upper())
    if row is None:
        raise KeyError(symbol)
    return VaultState(
        market_symbol=row.market_symbol,
        vault_tvl_usd=row.vault_tvl_usd,
        available_liquidity_usd=row.available_liquidity_usd,
        insurance_fund_usd=row.insurance_fund_usd,
        max_open_interest_usd=row.max_open_interest_usd,
        long_open_interest_usd=row.long_open_interest_usd,
        short_open_interest_usd=row.short_open_interest_usd,
    )


def persist_vault(session: Session, v: VaultState) -> None:
    row = session.get(MarketVault, v.market_symbol.upper())
    if row is None:
        row = MarketVault(market_symbol=v.market_symbol.upper())
        session.add(row)
    row.vault_tvl_usd = v.vault_tvl_usd
    row.available_liquidity_usd = v.available_liquidity_usd
    row.insurance_fund_usd = v.insurance_fund_usd
    row.max_open_interest_usd = v.max_open_interest_usd
    row.long_open_interest_usd = v.long_open_interest_usd
    row.short_open_interest_usd = v.short_open_interest_usd
