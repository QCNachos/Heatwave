from __future__ import annotations

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class MarketMakerStrategy(Strategy):
    name = "market_maker"
    cadence_seconds = cadence_seconds(name, 60)

    def evaluate(self, state):
        total = state.long_oi + state.short_oi
        if state.open_position:
            if total <= 0:
                return self.noop("seed maker inventory open")
            skew = (state.long_oi - state.short_oi) / total
            if state.open_position.side == "long" and skew > 0.20:
                return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="long skew too high")]
            if state.open_position.side == "short" and skew < -0.20:
                return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="short skew too high")]
            return self.noop("maker inventory balanced")
        side = "long" if state.long_oi <= state.short_oi else "short"
        return [Action(kind="open", side=side, margin_usdc=self.margin_usdc, leverage_bps=10_000, reason="seed balanced maker inventory")]
