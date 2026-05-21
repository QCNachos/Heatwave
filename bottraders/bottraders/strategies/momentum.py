from __future__ import annotations

from bottraders.config import cadence_seconds

from .base import Action, Strategy


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2.0 / (period + 1.0)
    out = values[0]
    for value in values[1:]:
        out = alpha * value + (1.0 - alpha) * out
    return out


class MomentumStrategy(Strategy):
    name = "momentum"
    cadence_seconds = cadence_seconds(name, 900)

    def evaluate(self, state):
        prices = [p for _ts, p in state.recent_marks]
        if len(prices) < 12:
            return self.noop("not enough price history")
        fast = ema(prices[-12:], 12)
        slow = ema(prices[-48:] if len(prices) >= 48 else prices, 48)
        desired = "long" if fast > slow * 1.001 else "short" if fast < slow * 0.999 else None
        if desired is None:
            return self.noop("ema spread inside threshold")
        if state.open_position:
            if state.open_position.side != desired:
                return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="momentum flipped")]
            return self.noop("momentum position already aligned")
        return [Action(kind="open", side=desired, margin_usdc=self.margin_usdc, leverage_bps=20_000, reason="ema crossover")]
