from __future__ import annotations

import statistics

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class MeanRevertStrategy(Strategy):
    name = "mean_revert"
    cadence_seconds = cadence_seconds(name, 300)

    def evaluate(self, state):
        prices = [p for _ts, p in state.recent_marks]
        if len(prices) < 24:
            return self.noop("not enough mean window")
        mean = statistics.fmean(prices)
        stdev = statistics.pstdev(prices) or 1.0
        z = (state.mark_price_usd - mean) / stdev
        if state.open_position and abs(z) < 0.5:
            return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="z-score reverted")]
        if state.open_position:
            return self.noop("waiting for z-score revert")
        if z > 2.0:
            return [Action(kind="open", side="short", margin_usdc=self.margin_usdc, leverage_bps=10_000, reason=f"z={z:.2f}")]
        if z < -2.0:
            return [Action(kind="open", side="long", margin_usdc=self.margin_usdc, leverage_bps=10_000, reason=f"z={z:.2f}")]
        return self.noop("z-score inside threshold")
