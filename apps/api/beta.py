"""HTTP surface for the public beta. No lab, settlement or publisher routes."""
from pathlib import Path

from flask import Flask
from sqlalchemy import select

from heatwave.attention import AttentionCache, attention_feed, bp as attention
from heatwave.db import get_engine
from heatwave.cohort import bp as cohort
from heatwave.coverage import bp as coverage
from heatwave.social import bp as social, init_social
from heatwave.streams import bp as streams, init_streams
from heatwave.waitlist import WaitlistEntry, bp as waitlist


def create_app() -> Flask:
    app = Flask(__name__, static_folder=None)
    engine = get_engine()
    if engine.url.get_backend_name() == "sqlite" and engine.url.database:
        Path(engine.url.database).parent.mkdir(parents=True, exist_ok=True)
    for table in (AttentionCache.__table__, WaitlistEntry.__table__):
        table.create(engine, checkfirst=True)
    init_social()
    init_streams()
    app.register_blueprint(streams)
    app.register_blueprint(coverage)
    app.register_blueprint(cohort)
    app.register_blueprint(social)
    app.register_blueprint(attention)
    app.register_blueprint(waitlist)

    @app.get("/health")
    def health():
        with engine.connect() as conn:
            conn.execute(select(AttentionCache.symbol).limit(1))
        return {"status": "ok"}

    @app.get("/ready")
    def ready():
        markets = attention_feed()["markets"]
        fresh = sum(m["status"] == "fresh" for m in markets)
        return {"fresh": fresh, "total": len(markets)}, 200 if fresh == len(markets) else 503

    return app
