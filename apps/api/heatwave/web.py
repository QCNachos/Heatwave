from __future__ import annotations

from flask import Flask
from flask_cors import CORS

from heatwave.db import get_engine, session_scope
from heatwave.config import get_cors_origins
from heatwave.routes.auth import bp as auth_bp
from heatwave.routes.bots import bp as bots_bp
from heatwave.routes.markets import bp as markets_bp
from heatwave.routes.oracle import bp as oracle_bp
from heatwave.routes.sim import bp as sim_bp
from heatwave.routes.trading import bp as trading_bp
from heatwave.seed import init_db, migrate_schema, seed_if_empty


def create_app() -> Flask:
    app = Flask(__name__)
    origins = get_cors_origins()
    CORS(app, resources={r"/api/*": {"origins": origins}, r"/health": {"origins": origins}})

    get_engine()
    init_db()
    migrate_schema()
    with session_scope() as session:
        seed_if_empty(session)

    app.register_blueprint(auth_bp)
    app.register_blueprint(markets_bp)
    app.register_blueprint(oracle_bp)
    app.register_blueprint(trading_bp)
    app.register_blueprint(sim_bp)
    app.register_blueprint(bots_bp)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
