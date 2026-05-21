from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[3]
_CSV = _REPO / "data" / "clavicular_hourly_social_oracle_data_with_ohlcv_2025-04-01_to_2026-03-31.csv"


@pytest.fixture()
def flask_client(tmp_path, monkeypatch):
    if not _CSV.exists():
        pytest.skip("CSV fixture missing under data/")
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("CSV_PATH", str(_CSV))
    monkeypatch.setenv("MODE", "demo")
    monkeypatch.setenv("ORACLE_MODE", "replay")
    monkeypatch.delenv("RAIN_SOCIAL_ORACLE_CSV", raising=False)
    monkeypatch.delenv("INSTAGRAM_GRAPH_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)

    from heatwave.db import reset_engine

    reset_engine()

    from heatwave.web import create_app

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

    reset_engine()

