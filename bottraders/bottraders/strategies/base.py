from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal

from bottraders.config import get_config
from bottraders.market_state import OpenPosition


ActionKind = Literal["open", "close", "liquidate", "noop"]
Side = Literal["long", "short"]


@dataclass(frozen=True)
class Action:
    kind: ActionKind
    side: Side | None = None
    margin_usdc: float = 0.0
    leverage_bps: int = 10_000
    target_position_pda: str | None = None
    reason: str = ""


@dataclass(frozen=True)
class MarketState:
    symbol: str
    mark_price_usd: float
    oracle_price_usd: float
    funding_rate_8h: float
    long_oi: float
    short_oi: float
    recent_marks: list[tuple[int, float]]
    open_position: OpenPosition | None
    all_open_positions: list[OpenPosition] = field(default_factory=list)

    @property
    def basis(self) -> float:
        return self.mark_price_usd / self.oracle_price_usd - 1.0 if self.oracle_price_usd else 0.0


class Strategy(ABC):
    name: str
    cadence_seconds: int

    def __init__(self, margin_usdc: float | None = None, leverage_bps: int = 10_000):
        cfg = get_config()
        self.margin_usdc = min(float(margin_usdc or cfg.default_margin_usdc), cfg.max_margin_usdc)
        self.leverage_bps = leverage_bps

    @abstractmethod
    def evaluate(self, state: MarketState) -> list[Action]:
        ...

    def noop(self, reason: str = "") -> list[Action]:
        return [Action(kind="noop", reason=reason)]
