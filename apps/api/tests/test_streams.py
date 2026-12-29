from unittest.mock import Mock

import pytest
from heatwave import streams as t
from heatwave.db import reset_engine

NOW=1800000000
KAI=dict(id="641972806", login="kaicenat",followers=51,banned=False,stream=None)
LIVE=dict(KAI,stream=dict(type="live",id="45",createdAt="2026-12-29T05:01:00Z",viewersCount=1000))


@pytest.fixture()
def db(tmp_path,monkeypatch):
    monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path/'streams.db'}")
    monkeypatch.setattr(t,"ROSTER",{"kaicenat":t.ROSTER["kaicenat"]})
    monkeypatch.setattr(t.time,"time",lambda: NOW)
    reset_engine()
    t.init_streams()
    yield
    reset_engine()


def channel(now=NOW):
    return t.stream_feed(now)["channels"][0]


@pytest.mark.parametrize("row", [dict(KAI,id="445"),dict(KAI,banned=True),dict(KAI,followers=-1),
    dict(KAI,stream={}),dict(LIVE,stream=dict(LIVE["stream"],viewersCount=True)),
    dict(LIVE,stream=dict(LIVE["stream"],createdAt="2099-01-01T00:00:00Z")),
    dict(LIVE,stream=dict(LIVE["stream"],viewersCount=None))])
def test_identity_missing_metrics_and_invalid_timestamps(row):
    with pytest.raises(t.FeedError):
        t.parse_channel("kaicenat",[row],NOW)


@pytest.mark.parametrize("answer,state",[("1150","close"),("1151","diverged"),
    ("kaicenat is offline","diverged"),("sorry","single"),("999","close")])
def test_cross_check_never_replaces_primary_count(answer,state):
    p=t.parse_channel("kaicenat",[LIVE],NOW)
    t.compare(p,"kaicenat",answer)
    assert p["viewers"]==1000 and p["check"]==state


def test_live_offline_missing_and_expiry(db,monkeypatch):
    assert channel()["status"]=="unavailable"
    read=Mock(return_value=[KAI])
    monkeypatch.setattr(t,"read",read)
    assert t.refresh_streams(None)
    assert t.refresh_streams(None)
    read.assert_called_once()
    assert channel()["status"]=="fresh"
    assert channel()["history"][0]["viewers"] is None
    assert channel(NOW+600)["status"]=="stale"
    assert channel(NOW+86400)["status"]=="unavailable"


def test_transient_failure_keeps_history_revocation_discards_it(db,monkeypatch):
    monkeypatch.setattr(t,"read",Mock(side_effect=[[LIVE],"990"]))
    assert t.refresh_streams(None,lambda _:None)
    assert channel()["history"][0]["check"]=="close"
    t.save("kaicenat",NOW+300,reason="source_error")
    assert channel(NOW+300)["status"]=="stale"
    t.save("kaicenat",NOW+600,reason="identity_mismatch")
    assert not channel(NOW+600)["history"]


def test_backoff_survives_restart(db,monkeypatch):
    read=Mock(side_effect=t.FeedError("rate_limited",600))
    monkeypatch.setattr(t,"read",read)
    assert not t.refresh_streams(None)
    reset_engine()
    monkeypatch.setattr(t.time,"time",lambda: NOW+301)
    assert not t.refresh_streams(None)
    read.assert_called_once()


def test_secondary_failure_and_readiness(db,monkeypatch):
    from beta import create_app
    monkeypatch.setattr(t,"read",Mock(side_effect=[[LIVE],t.FeedError("rate_limited",650)]))
    t.refresh_streams(None,lambda _:None)
    c=create_app().test_client()
    assert c.get("/streams-ready").status_code==503
    assert c.get("/api/live").json["live"][0]["viewers"]==1000
    assert c.get("/api/streams").json["channels"][0]["history"][0]["check"]=="single"
    assert c.post("/api/streams").status_code==405
    assert c.post("/api/live").status_code==405


def test_offline_run_compression_preserves_session_boundaries(db):
    for i,record in enumerate([LIVE,KAI,KAI,KAI,LIVE]):
        stamp=NOW-1200+i*300
        t.save("kaicenat",stamp,t.parse_channel("kaicenat",[record],stamp))
    h=channel()["history"]
    assert [p["at"] for p in h]==[NOW-1200,NOW-900,NOW]


def test_public_coverage_excludes_stale_activity_and_identifiers(db,monkeypatch):
    import heatwave.coverage as coverage
    from beta import create_app
    from datetime import UTC, datetime

    class Now(datetime):
        @classmethod
        def now(cls,tz):
            return datetime.fromtimestamp(NOW,UTC)

    monkeypatch.setattr(coverage,"datetime",Now)
    c=create_app().test_client()
    r=c.get("/api/coverage")
    assert len(r.json["sources"])==9
    assert r.json["sources"][0]["active"] is None
    t.save("kaicenat",NOW-700,t.parse_channel("kaicenat",[LIVE],NOW-700))
    stale=c.get("/api/coverage").json["sources"][0]
    assert stale["active"] is None and stale["stale"]==1
    t.save("kaicenat",NOW,t.parse_channel("kaicenat",[KAI],NOW))
    r=c.get("/api/coverage")
    assert r.json["sources"][0]["active"]==0
    assert "kaicenat" not in r.get_data(as_text=True)
    assert c.post("/api/coverage").status_code==405
