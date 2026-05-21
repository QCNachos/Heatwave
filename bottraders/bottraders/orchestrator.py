from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from heatwave.models import BotTrade

from .chain import PerpClient
from .config import DEFAULT_BOT_NAMES, get_config
from .market_state import build_state
from .persistence import ensure_bot, record_equity, record_trade, session_scope
from .strategies import STRATEGY_CLASSES
from .strategies.base import Action

log = logging.getLogger("bottraders")


@dataclass(frozen=True)
class BotRuntime:
    bot_id: int
    bot_name: str
    strategy_name: str
    strategy: object
    client: PerpClient


def _pnl(open_trade: BotTrade, exit_price: float) -> float:
    if not open_trade.entry_or_exit_price_usd:
        return 0.0
    notional = open_trade.margin_usdc * (open_trade.leverage_bps / 10_000.0)
    if open_trade.side == "long":
        return notional * (exit_price / open_trade.entry_or_exit_price_usd - 1.0)
    return notional * (open_trade.entry_or_exit_price_usd / exit_price - 1.0) if exit_price else 0.0


def build_runtimes(selected_strategy: str | None = None) -> list[BotRuntime]:
    out: list[BotRuntime] = []
    for strategy_name, cls in STRATEGY_CLASSES.items():
        if selected_strategy and strategy_name != selected_strategy:
            continue
        bot_name = DEFAULT_BOT_NAMES[strategy_name]
        bot = ensure_bot(bot_name, strategy_name)
        out.append(
            BotRuntime(
                bot_id=bot.id,
                bot_name=bot_name,
                strategy_name=strategy_name,
                strategy=cls(),
                client=PerpClient(bot_name),
            )
        )
    return out


def run_action(runtime: BotRuntime, action: Action, state) -> str:
    cfg = get_config()
    if action.kind == "noop":
        return "noop"
    with session_scope() as session:
        if action.kind == "open" and action.side:
            result = runtime.client.open_position(
                action.side,
                action.margin_usdc,
                action.leverage_bps,
                state.mark_price_usd,
            )
            if result.error_message:
                log.warning("%s open failed: %s", runtime.bot_name, result.error_message)
                return "error"
            record_trade(
                session,
                runtime.bot_id,
                cfg.market_symbol,
                "open",
                action.side,
                action.margin_usdc,
                action.leverage_bps,
                result.price_usd,
                None,
                result.position_pda,
                result.tx_signature,
            )
            record_equity(session, runtime.bot_id, 0.0, action.margin_usdc, 0.0)
            return result.tx_signature

        if action.kind in {"close", "liquidate"} and action.target_position_pda:
            open_trade = (
                session.query(BotTrade)
                .filter(
                    BotTrade.position_pda == action.target_position_pda,
                    BotTrade.action == "open",
                )
                .order_by(BotTrade.created_at.desc())
                .first()
            )
            if action.kind == "close":
                result = runtime.client.close_position(action.target_position_pda, state.mark_price_usd)
            else:
                result = runtime.client.liquidate_position(action.target_position_pda, state.mark_price_usd)
            if result.error_message:
                log.warning("%s %s failed: %s", runtime.bot_name, action.kind, result.error_message)
                return "error"
            pnl = _pnl(open_trade, result.price_usd) if open_trade else 0.0
            record_trade(
                session,
                runtime.bot_id,
                cfg.market_symbol,
                action.kind,
                open_trade.side if open_trade else None,
                open_trade.margin_usdc if open_trade else 0.0,
                open_trade.leverage_bps if open_trade else 10_000,
                result.price_usd,
                pnl,
                result.position_pda,
                result.tx_signature,
            )
            record_equity(session, runtime.bot_id, max(0.0, pnl), 0.0, pnl)
            return result.tx_signature
    return "ignored"


def run_once(runtime: BotRuntime) -> list[str]:
    with session_scope() as session:
        state = build_state(session, runtime.bot_id)
    actions = runtime.strategy.evaluate(state)  # type: ignore[attr-defined]
    txs = []
    for action in actions:
        tx = run_action(runtime, action, state)
        if tx != "noop":
            txs.append(tx)
    return txs


def start(selected_strategy: str | None = None) -> None:
    from apscheduler.schedulers.background import BackgroundScheduler

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    scheduler = BackgroundScheduler(timezone="UTC")
    runtimes = build_runtimes(selected_strategy)
    for rt in runtimes:
        cadence = getattr(rt.strategy, "cadence_seconds")
        scheduler.add_job(
            lambda runtime=rt: log.info("%s txs=%s", runtime.strategy_name, run_once(runtime)),
            "interval",
            seconds=cadence,
            id=f"{rt.bot_name}-{rt.strategy_name}",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        log.info("scheduled %s every %ss", rt.strategy_name, cadence)
    scheduler.start()
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        scheduler.shutdown()
