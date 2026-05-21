from __future__ import annotations

from bottraders.config import cadence_seconds

from .base import Action, Strategy


class LiquidatorStrategy(Strategy):
    name = "liquidator"
    cadence_seconds = cadence_seconds(name, 30)

    def evaluate(self, state):
        candidates = []
        for pos in state.all_open_positions:
            if pos.entry_price_usd <= 0:
                continue
            if pos.side == "long":
                pnl_pct = state.mark_price_usd / pos.entry_price_usd - 1.0
            else:
                pnl_pct = pos.entry_price_usd / state.mark_price_usd - 1.0 if state.mark_price_usd else 0.0
            leverage = pos.leverage_bps / 10_000.0
            loss_to_margin = max(0.0, -pnl_pct * leverage)
            if loss_to_margin >= 0.90:
                candidates.append(
                    Action(
                        kind="liquidate",
                        target_position_pda=pos.position_pda,
                        reason=f"loss_to_margin={loss_to_margin:.2%}",
                    )
                )
        return candidates or self.noop("no liquidations")
