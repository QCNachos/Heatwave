from datetime import datetime, timezone

from heatwave.data_loader import get_candles_interval, total_rows


def test_demo_mode_allows_minute_replay_candles(flask_client):
    candles = get_candles_interval(total_rows() - 1, "1m", max_bars=120)
    times = [c["time"] for c in candles]

    assert candles
    assert times == sorted(times)
    assert len(times) == len(set(times))


def test_production_blocks_simulator(flask_client, monkeypatch):
    monkeypatch.setenv("MODE", "production")

    res = flask_client.post("/api/sim/advance", json={"steps": 1})

    assert res.status_code == 403


def test_production_blocks_fake_trading(flask_client, monkeypatch):
    monkeypatch.setenv("MODE", "production")

    res = flask_client.post(
        "/api/trade/open",
        json={"marketSymbol": "CLAV", "side": "long", "marginUsd": 100, "leverage": 2},
    )

    assert res.status_code == 403


def test_rain_refresh_without_credentials_creates_demo_candles(flask_client):
    res = flask_client.post("/api/oracle/RAIN/refresh")
    assert res.status_code == 200

    candles = flask_client.get("/api/markets/RAIN/candles?interval=1m").get_json()["candles"]
    assert candles
    trades = flask_client.get("/api/markets/RAIN/recent-trades").get_json()["trades"]
    assert trades


def test_production_rain_refresh_without_credentials_stays_empty(flask_client, monkeypatch):
    monkeypatch.setenv("MODE", "production")
    res = flask_client.post("/api/oracle/RAIN/refresh")
    assert res.status_code == 200

    candles = flask_client.get("/api/markets/RAIN/candles?interval=1m").get_json()["candles"]
    assert candles == []


def test_rain_candle_endpoint_returns_sorted_unique_times(flask_client):
    from heatwave.db import session_scope
    from heatwave.market_candle_builder import generate_demo_market_candles
    from heatwave.models import SocialOracleSnapshot

    with session_scope() as session:
        row = SocialOracleSnapshot(
            market_symbol="RAIN",
            timestamp_utc=datetime.now(timezone.utc),
            instagram_status="ok",
            x_status="missing_credentials",
            confidence=0.6,
            fair_price_usd=100.0,
            mark_price_usd=101.0,
            level_score=60.0,
            momentum_score=70.0,
            normalized_popularity_score=63.33,
            followers_total=1_000_000.0,
            engagement_1h=5_000.0,
            raw_json="{}",
        )
        session.add(row)
        session.flush()
        generate_demo_market_candles(session, row)

    for interval in ["1m", "5m", "15m", "1h", "4h", "1d", "1w"]:
        body = flask_client.get(f"/api/markets/RAIN/candles?interval={interval}").get_json()
        times = [c["time"] for c in body["candles"]]
        assert times == sorted(times)
        assert len(times) == len(set(times))
