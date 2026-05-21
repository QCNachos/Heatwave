from __future__ import annotations

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class OracleArbStrategy(Strategy):
    name = "oracle_arb"
    cadence_seconds = cadence_seconds(name, 30)

    def evaluate(self, state):
        basis = state.basis
        if state.open_position:
            if abs(basis) <= 0.001:
                return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="basis reverted")]
            return self.noop("position already open")
        if basis > 0.005:
            return [Action(kind="open", side="short", margin_usdc=self.margin_usdc, leverage_bps=20_000, reason="mark rich vs oracle")]
        if basis < -0.005:
            return [Action(kind="open", side="long", margin_usdc=self.margin_usdc, leverage_bps=20_000, reason="mark cheap vs oracle")]
        return self.noop("basis inside threshold")
