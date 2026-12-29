from heatwave.db import reset_engine


def test_public_routes_are_isolated(tmp_path, monkeypatch):
    from beta import create_app
    from sqlalchemy import inspect
    from heatwave.db import get_engine

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'var' / 'beta.db'}")
    monkeypatch.setenv("CSV_PATH", "/does/not/exist")
    reset_engine()
    try:
        with create_app().test_client() as client:
            assert set(inspect(get_engine()).get_table_names()) == {"attention_cache", "beta_waitlist", "social_cache", "sky_cursor", "sky_mention", "sky_day", "stream_state"}
            assert client.get("/health").status_code == 200
            assert client.get("/ready").status_code == 503
            assert client.get("/social-ready").status_code == 503
            assert len(client.get("/api/social").json["creators"]) == 20
            assert client.post("/api/social").status_code == 405
            assert client.get("/api/attention").json["markets"]
            assert client.post("/api/waitlist", json={"email": "test@example.org", "consent": True}).json == {"ok": True}
            assert client.get("/api/waitlist").status_code == 405
            for path in ("/api/portfolio", "/api/sim/advance-day", "/api/trade/open",
                         "/api/oracle/refresh-all", "/api/bots", "/api/auth"):
                assert client.post(path).status_code == 404
                assert client.get(path).status_code == 404
    finally:
        reset_engine()
