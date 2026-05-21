from __future__ import annotations

from flask import Blueprint, jsonify, request

from heatwave.config import is_production_mode
from heatwave.db import session_scope
from heatwave.onchain_perp import (
    is_onchain_perp_symbol,
    onchain_market_addresses,
    onchain_position_pda,
)
from heatwave.trading import close_all, close_position, get_portfolio, open_position, preview_trade

bp = Blueprint("trading", __name__, url_prefix="/api")


@bp.get("/portfolio")
def portfolio():
    with session_scope() as session:
        return jsonify(get_portfolio(session))


@bp.post("/trade/open")
def trade_open():
    if is_production_mode():
        return jsonify({"error": "real_order_flow_not_configured"}), 403
    body = request.get_json(force=True, silent=True) or {}
    try:
        with session_scope() as session:
            pos = open_position(session, body)
        return jsonify({"position": pos})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/trade/close")
def trade_close():
    if is_production_mode():
        return jsonify({"error": "real_order_flow_not_configured"}), 403
    body = request.get_json(force=True, silent=True) or {}
    pid = body.get("positionId") or body.get("id")
    if pid is None:
        return jsonify({"error": "positionId required"}), 400
    try:
        with session_scope() as session:
            pos = close_position(session, int(pid))
        return jsonify({"position": pos})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/trade/close-all")
def trade_close_all():
    if is_production_mode():
        return jsonify({"error": "real_order_flow_not_configured"}), 403
    with session_scope() as session:
        out = close_all(session)
    return jsonify({"positions": out})


@bp.post("/trade/preview")
def trade_preview():
    if is_production_mode():
        return jsonify({"error": "real_order_flow_not_configured"}), 403
    body = request.get_json(force=True, silent=True) or {}
    with session_scope() as session:
        return jsonify(preview_trade(session, body))


@bp.get("/onchain/<symbol>/addresses")
def onchain_addresses(symbol: str):
    if not is_onchain_perp_symbol(symbol):
        return jsonify({"error": "symbol_not_onchain", "symbol": symbol.upper()}), 404
    payload = onchain_market_addresses(symbol)
    if payload is None:
        return jsonify({"error": "onchain_program_not_configured"}), 503
    return jsonify(payload)


@bp.get("/onchain/<symbol>/position-pda")
def onchain_position(symbol: str):
    owner = request.args.get("owner")
    nonce_raw = request.args.get("nonce", "0")
    if not owner:
        return jsonify({"error": "owner_required"}), 400
    try:
        nonce = int(nonce_raw)
    except ValueError:
        return jsonify({"error": "nonce_must_be_int"}), 400
    pda = onchain_position_pda(symbol, owner, nonce)
    if pda is None:
        return jsonify({"error": "onchain_program_not_configured"}), 503
    return jsonify({"symbol": symbol.upper(), "owner": owner, "nonce": nonce, "positionPda": pda})
