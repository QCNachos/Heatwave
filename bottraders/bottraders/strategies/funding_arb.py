from __future__ import annotations

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class FundingArbStrategy(Strategy):
    name = "funding_arb"
    cadence_seconds = cadence_seconds(name, 300)

    def evaluate(self, state):
        fr = state.funding_rate_8h
        if state.open_position:
            wants_long = fr < -0.0005
            wants_short = fr > 0.0005
            if (state.open_position.side == "long" and wants_short) or (state.open_position.side == "short" and wants_long):
                return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="funding flipped")]
            return self.noop("funding position already aligned")
        if fr < -0.0005:
            return [Action(kind="open", side="long", margin_usdc=self.margin_usdc, leverage_bps=10_000, reason="negative funding")]
        if fr > 0.0005:
            return [Action(kind="open", side="short", margin_usdc=self.margin_usdc, leverage_bps=10_000, reason="positive funding")]
        return self.noop("funding inside threshold")
