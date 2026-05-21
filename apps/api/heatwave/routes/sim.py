from __future__ import annotations

from flask import Blueprint, jsonify, request

from heatwave.config import is_production_mode
from heatwave.db import session_scope
from heatwave.simulator import advance_day, advance_hour, advance_steps, reset_sim, sim_public_dict

bp = Blueprint("sim", __name__, url_prefix="/api/sim")


@bp.get("/state")
def state():
    if is_production_mode():
        return jsonify({"error": "simulator_disabled_in_production"}), 403
    with session_scope() as session:
        return jsonify(sim_public_dict(session))


@bp.post("/advance-hour")
def do_advance_hour():
    if is_production_mode():
        return jsonify({"error": "simulator_disabled_in_production"}), 403
    with session_scope() as session:
        return jsonify(advance_hour(session))


@bp.post("/advance")
def do_advance():
    if is_production_mode():
        return jsonify({"error": "simulator_disabled_in_production"}), 403
    body = request.get_json(force=True, silent=True) or {}
    steps = int(body.get("steps", 1))
    with session_scope() as session:
        return jsonify(advance_steps(session, steps))


@bp.post("/advance-day")
def do_advance_day():
    if is_production_mode():
        return jsonify({"error": "simulator_disabled_in_production"}), 403
    with session_scope() as session:
        return jsonify(advance_day(session))


@bp.post("/reset")
def do_reset():
    if is_production_mode():
        return jsonify({"error": "simulator_disabled_in_production"}), 403
    with session_scope() as session:
        return jsonify(reset_sim(session))
