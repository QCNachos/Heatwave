from pathlib import Path

import pytest

# Configure env and DB before importing app (fresh engine).
_REPO = Path(__file__).resolve().parents[3]
_CSV = _REPO / "data" / "clavicular_hourly_social_oracle_data_with_ohlcv_2025-04-01_to_2026-03-31.csv"


@pytest.fixture()
def flask_client(tmp_path, monkeypatch):
    if not _CSV.exists():
        pytest.skip("CSV fixture missing under data/")
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("CSV_PATH", str(_CSV))

    from heatwave.db import reset_engine

    reset_engine()

    from heatwave.web import create_app

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

    reset_engine()


def test_open_position_and_portfolio(flask_client):
    r = flask_client.post(
        "/api/trade/open",
        json={"marketSymbol": "CLAV", "side": "long", "marginUsd": 100, "leverage": 2, "orderType": "market"},
    )
    assert r.status_code == 200, r.get_json()
    pid = r.get_json()["position"]["id"]
    pr = flask_client.get("/api/portfolio")
    assert pr.status_code == 200
    positions = pr.get_json()["positions"]
    assert any(p["id"] == pid for p in positions)


def test_insufficient_margin(flask_client):
    r = flask_client.post(
        "/api/trade/open",
        json={"marketSymbol": "CLAV", "side": "long", "marginUsd": 1_000_000, "leverage": 100, "orderType": "market"},
    )
    assert r.status_code == 400
