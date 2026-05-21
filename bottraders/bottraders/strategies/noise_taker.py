from __future__ import annotations

import random

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class NoiseTakerStrategy(Strategy):
    name = "noise_taker"
    cadence_seconds = cadence_seconds(name, 120)

    def evaluate(self, state):
        if state.open_position and random.random() < 0.35:
            return [Action(kind="close", target_position_pda=state.open_position.position_pda, reason="random close")]
        if state.open_position:
            return self.noop("noise position held")
        side = "long" if random.random() >= 0.5 else "short"
        margin = min(5.0, self.margin_usdc)
        return [Action(kind="open", side=side, margin_usdc=margin, leverage_bps=10_000, reason="random tape flow")]
