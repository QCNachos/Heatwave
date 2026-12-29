from datetime import UTC, date, datetime, timedelta
from unittest.mock import Mock

import pytest
import requests
from flask import Flask

from heatwave import attention
from heatwave import attention_refresh as worker
from heatwave.db import get_engine, reset_engine


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'attention.db'}")
    reset_engine()
    attention.AttentionCache.__table__.create(get_engine())
    app = Flask(__name__)
    app.testing = True
    app.register_blueprint(attention.bp)
    yield app.test_client()
    reset_engine()


def _rows(article="MrBeast", views=(100, 125), through=None):
    through = through or datetime.now(UTC).date() - timedelta(days=1)
    return {
        "items": [
            {
                "project": "en.wikipedia", "article": article, "access": "all-access",
                "agent": "user", "granularity": "daily", "views": count,
                "timestamp": (through - timedelta(days=len(views) - 1 - i)).strftime("%Y%m%d00"),
            }
            for i, count in enumerate(views)
        ]
    }


def _refresh(monkeypatch, rows=None):
    monkeypatch.setattr(worker, "ARTICLES", {"MRBEAST": attention.ARTICLES["MRBEAST"]})
    monkeypatch.setattr(worker, "_get", Mock(side_effect=[
        {"query": {"pages": [{"ns": 0, "pageid": 58920328, "title": "MrBeast"}]}},
        rows if rows is not None else _rows(),
    ]))
    return worker.refresh()


def _get(client, symbol="MRBEAST"):
    data = client.get("/api/attention").json
    return next(m for m in data["markets"] if m["symbol"] == symbol)


def test_archive_never_fresh_and_no_network_on_read(client, monkeypatch):
    monkeypatch.setattr(requests.Session, "get", Mock(side_effect=AssertionError("network")))
    data = client.get("/api/attention")
    assert data.status_code == 200
    assert set(m["symbol"] for m in data.json["markets"]) == set(attention.ARTICLES)
    for row in data.json["markets"]:
        assert row["status"] == "stale" and row["staleReason"] == "archive"
        assert row["checkedAt"] is None
        assert 2 <= len(row["series"]) <= attention.DAYS
        assert row["series"][-1] == {"date": row["asOf"], "views": row["views"]}
        assert row["sourceUrl"].startswith("https://wikimedia.org/api/rest_v1/metrics/pageviews/")
        assert all(type(p["views"]) is int and p["views"] >= 0 for p in row["series"])
    assert "Charli_D%27Amelio" in _get(client, "CHARLI")["sourceUrl"]
    assert client.post("/api/attention").status_code == 405


def test_no_cache(client, monkeypatch):
    monkeypatch.setattr(attention, "_bundled", lambda: {})
    row = _get(client)
    assert row["status"] == "unavailable" and row["series"] == []
    assert row["views"] is row["changePct"] is row["asOf"] is None


def test_refresh_persists_across_restarts_and_recovers_from_errors(client, monkeypatch):
    _refresh(monkeypatch, _rows(views=(110, 100, 125)))
    reset_engine()
    fresh = _get(client)
    assert fresh["status"] == "fresh" and fresh["changePct"] == 25
    assert fresh["views"] == 125 and fresh["checkedAt"] and fresh["updatedAt"]
    for bad, reason in (
        (requests.Timeout(), "source_error"),
        (_rows("Kai_Cenat"), "invalid_payload"),
        (_rows(), "truncated_series"),
        (_rows(through=datetime.now(UTC).date() - timedelta(days=3)), "regressed_series"),
    ):
        _refresh(monkeypatch, bad)
        stale = _get(client)
        assert stale["status"] == "stale" and stale["staleReason"] == reason
        assert stale["series"] == fresh["series"]
        assert stale["updatedAt"] == fresh["updatedAt"]
    _refresh(monkeypatch, _rows(views=(15, 0, 5)))
    recovered = _get(client)
    assert recovered["status"] == "fresh" and recovered["changePct"] is None


@pytest.mark.parametrize("field,value", [
    ("project", "fr.wikipedia"), ("access", "mobile-web"), ("agent", "all-agents"),
    ("granularity", "hourly"), ("views", -1), ("views", True), ("views", 6.0),
    ("views", "32"), ("views", 1_000_000_001), ("timestamp", "2026122003"),
    ("timestamp", "2026121900"), ("timestamp", "2026121700"), ("timestamp", "2026122100"),
])
def test_reject_invalid_rows(field, value):
    end = date(2026, 12, 20)
    data = _rows(through=end)
    data["items"][-1][field] = value
    with pytest.raises(ValueError):
        worker._parse(data, "MrBeast", end)


def test_reject_internal_gap_and_bound_history():
    end = date(2026, 12, 20)
    data = _rows(views=range(91), through=end)
    assert worker._parse(data, "MrBeast", end)["views"] == list(range(1, 91))
    del data["items"][5]
    with pytest.raises(ValueError):
        worker._parse(data, "MrBeast", end)


def test_age_tracks_observation_and_worker_independently():
    now = datetime(2026, 12, 23, 12, tzinfo=UTC)
    for days, hours, reason in [
        (2, 1, None), (3, 1, "publication_delay"), (0, 1, "publication_delay"),
        (1, 13, "worker_idle"), (1, -2, "worker_idle"),
    ]:
        row = attention.AttentionCache(symbol="MRBEAST", snapshot={
            "article": "MrBeast", "views": [1, 4],
            "start": (now.date() - timedelta(days=days + 1)).isoformat(),
            "updatedAt": (now - timedelta(hours=hours)).isoformat(),
        })
        market = attention._market("MRBEAST", row, now)
        assert market["staleReason"] == reason
        assert market["status"] == ("stale" if reason else "fresh")


def test_redirect_and_mismatch_stop_publication_for_that_article(client, monkeypatch):
    monkeypatch.setattr(worker, "ARTICLES", {k: attention.ARTICLES[k] for k in ("MRBEAST", "KAI", "RAIN")})
    get = Mock(side_effect=[{"query": {"pages": [
        {"ns": 0, "pageid": 58920328, "title": "MrBeast", "redirect": True},
        {"ns": 0, "pageid": 72139091, "title": "Somebody Else"},
        {"ns": 0, "pageid": 77649903, "title": "Sophie Rain"},
    ]}}, _rows("Sophie_Rain")])
    monkeypatch.setattr(worker, "_get", get)
    worker.refresh()
    assert get.call_count == 2
    assert _get(client)["staleReason"] == _get(client, "KAI")["staleReason"] == "title_changed"
    assert _get(client, "RAIN")["status"] == "fresh"


def test_stop_entire_batch_on_throttle(client, monkeypatch):
    get = Mock(return_value=Mock(status_code=429, headers={"Retry-After": "24680"}))
    monkeypatch.setattr(requests.Session, "get", get)
    assert worker.refresh() == 24680
    assert get.call_count == 1
    assert _get(client)["staleReason"] == "rate_limited"


def test_bounded_network_retry(monkeypatch):
    http = Mock()
    http.get.side_effect = requests.Timeout()
    sleep = Mock()
    monkeypatch.setattr(worker.time, "sleep", sleep)
    with pytest.raises(requests.Timeout):
        worker._get(http, "https://wikimedia.org/")
    assert http.get.call_count == 2 and sleep.call_count == 1
    assert http.get.call_args.kwargs["timeout"] == (5, 12)
