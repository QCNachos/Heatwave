from __future__ import annotations

from flask import Blueprint, jsonify

from heatwave.creator_registry import get_creator
from heatwave.db import session_scope
from heatwave.onchain_publisher import fetch_onchain_oracle, publisher_enabled
from heatwave.oracle import methodology_payload
from heatwave.rain_live_oracle import (
    platform_history,
    refresh_rain_oracle,
    refresh_social_oracle,
    rain_live_status,
    social_oracle_status,
)
from heatwave.privy_auth import require_privy_auth
from heatwave.social_scheduler import refresh_all_due

bp = Blueprint("oracle", __name__, url_prefix="/api/oracle")


@bp.get("/RAIN/status")
def rain_status():
    with session_scope() as session:
        return jsonify(rain_live_status(session))


@bp.post("/RAIN/refresh")
@require_privy_auth
def rain_refresh():
    with session_scope() as session:
        return jsonify(refresh_rain_oracle(session))


@bp.get("/<symbol>/status")
def symbol_status(symbol: str):
    if get_creator(symbol) is None:
        return jsonify({"error": "unknown_creator"}), 404
    with session_scope() as session:
        return jsonify(social_oracle_status(session, symbol))


@bp.get("/<symbol>/<platform>/history")
def symbol_platform_history(symbol: str, platform: str):
    if get_creator(symbol) is None:
        return jsonify({"error": "unknown_creator"}), 404
    with session_scope() as session:
        return jsonify(platform_history(session, symbol, platform))


@bp.post("/<symbol>/refresh")
@require_privy_auth
def symbol_refresh(symbol: str):
    if get_creator(symbol) is None:
        return jsonify({"error": "unknown_creator"}), 404
    with session_scope() as session:
        return jsonify(refresh_social_oracle(session, symbol))


@bp.post("/refresh-all")
@require_privy_auth
def refresh_all():
    with session_scope() as session:
        return jsonify(refresh_all_due(session))


@bp.get("/methodology")
def methodology():
    return jsonify(methodology_payload())


@bp.get("/<symbol>/onchain")
def onchain_status(symbol: str):
    if get_creator(symbol) is None and symbol.upper() not in {"RAIN", "CLAV", "KAI"}:
        return jsonify({"error": "unknown_symbol"}), 404
    payload = fetch_onchain_oracle(symbol)
    if payload is None:
        return jsonify({"symbol": symbol.upper(), "publisherEnabled": publisher_enabled(), "onchain": None})
    return jsonify({"symbol": symbol.upper(), "publisherEnabled": publisher_enabled(), "onchain": payload})

