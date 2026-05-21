from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy import func, select

from heatwave.config import get_solana_publisher_config, solana_explorer_tx_url
from heatwave.db import session_scope
from heatwave.models import BotEquitySnapshot, BotIdentity, BotTrade

bp = Blueprint("bots", __name__, url_prefix="/api")


def _trade_payload(row: BotTrade) -> dict:
    return {
        "id": row.id,
        "botId": row.bot_id,
        "marketSymbol": row.market_symbol,
        "action": row.action,
        "side": row.side,
        "marginUsdc": row.margin_usdc,
        "leverageBps": row.leverage_bps,
        "priceUsd": row.entry_or_exit_price_usd,
        "pnlUsdc": row.pnl_usdc,
        "positionPda": row.position_pda,
        "txSignature": row.tx_signature,
        "explorerUrl": solana_explorer_tx_url(row.tx_signature, get_solana_publisher_config()["cluster"])
        if row.tx_signature
        else None,
        "createdAt": row.created_at.isoformat(),
    }


def _equity_payload(row: BotEquitySnapshot | None) -> dict | None:
    if row is None:
        return None
    return {
        "capturedAt": row.captured_at.isoformat(),
        "usdcBalance": row.usdc_balance,
        "openPositionValueUsd": row.open_position_value_usd,
        "realizedPnlUsdc": row.realized_pnl_usdc,
        "equityUsd": row.usdc_balance + row.open_position_value_usd,
    }


@bp.get("/bots")
def list_bots():
    with session_scope() as session:
        bots = list(session.scalars(select(BotIdentity).order_by(BotIdentity.strategy.asc())))
        out = []
        for bot in bots:
            latest_equity = session.scalars(
                select(BotEquitySnapshot)
                .where(BotEquitySnapshot.bot_id == bot.id)
                .order_by(BotEquitySnapshot.captured_at.desc())
                .limit(1)
            ).first()
            latest_trade = session.scalars(
                select(BotTrade).where(BotTrade.bot_id == bot.id).order_by(BotTrade.created_at.desc()).limit(1)
            ).first()
            trade_count = session.scalar(select(func.count(BotTrade.id)).where(BotTrade.bot_id == bot.id)) or 0
            wins = session.scalar(
                select(func.count(BotTrade.id)).where(BotTrade.bot_id == bot.id, BotTrade.pnl_usdc > 0)
            ) or 0
            closes = session.scalar(
                select(func.count(BotTrade.id)).where(BotTrade.bot_id == bot.id, BotTrade.pnl_usdc.is_not(None))
            ) or 0
            out.append(
                {
                    "id": bot.id,
                    "name": bot.name,
                    "strategy": bot.strategy,
                    "pubkey": bot.pubkey,
                    "createdAt": bot.created_at.isoformat(),
                    "tradeCount": trade_count,
                    "winRate": (wins / closes) if closes else 0.0,
                    "latestTrade": _trade_payload(latest_trade) if latest_trade else None,
                    "latestEquity": _equity_payload(latest_equity),
                }
            )
        return jsonify({"bots": out})


@bp.get("/bots/<int:bot_id>/trades")
def bot_trades(bot_id: int):
    limit = min(int(request.args.get("limit", "50")), 250)
    with session_scope() as session:
        rows = list(
            session.scalars(
                select(BotTrade).where(BotTrade.bot_id == bot_id).order_by(BotTrade.created_at.desc()).limit(limit)
            )
        )
        return jsonify({"trades": [_trade_payload(row) for row in rows]})


@bp.get("/bots/<int:bot_id>/equity")
def bot_equity(bot_id: int):
    limit = min(int(request.args.get("limit", "250")), 1000)
    with session_scope() as session:
        rows = list(
            session.scalars(
                select(BotEquitySnapshot)
                .where(BotEquitySnapshot.bot_id == bot_id)
                .order_by(BotEquitySnapshot.captured_at.asc())
                .limit(limit)
            )
        )
        return jsonify({"points": [_equity_payload(row) for row in rows]})


@bp.get("/markets/<symbol>/bot-trades")
def market_bot_trades(symbol: str):
    limit = min(int(request.args.get("limit", "50")), 250)
    with session_scope() as session:
        rows = list(
            session.scalars(
                select(BotTrade)
                .where(BotTrade.market_symbol == symbol.upper())
                .order_by(BotTrade.created_at.desc())
                .limit(limit)
            )
        )
        return jsonify({"trades": [_trade_payload(row) for row in rows]})
