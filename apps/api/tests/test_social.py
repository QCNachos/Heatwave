from datetime import UTC, datetime, timedelta
import json
import pytest

from heatwave.db import reset_engine, session_scope
from heatwave.social import SocialCache, init_social, signal, social_feed
from heatwave.tag_feed import TagFeedError
from heatwave.video_feed import VideoFeedError
import social_worker as worker

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
DAYS = [{"date": (NOW.date() - timedelta(days=i)).isoformat(), "accounts": 2, "uses": 3}
        for i in range(6, 0, -1)]
TAGS = dict(tag="mrbeast", observedAt=NOW.isoformat(), days=DAYS)
VIDEOS = dict(channelId=worker.CHANNELS["MRBEAST"], channelName="MrBeast",
              observedAt=NOW.isoformat(), videos=[dict(id="abcdefghijk", views=100)])


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'social.db'}")
    monkeypatch.delenv("HEATWAVE_YOUTUBE_MODE", raising=False)
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    monkeypatch.setattr(worker, "TAGS", {"MRBEAST": "mrbeast"})
    monkeypatch.setattr(worker, "CHANNELS", {"MRBEAST": VIDEOS["channelId"]})
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp())
    reset_engine()
    init_social()
    yield
    reset_engine()


def refresh(provider="mastodon"):
    return worker.refresh_provider(provider, None, pause=lambda seconds: None)


def read(provider="mastodon", now=NOW):
    return social_feed(now)["creators"][0][provider]


def test_no_network_on_public_reads_and_no_zero_fill(monkeypatch):
    monkeypatch.setattr(worker, "_fetch", lambda *a: pytest.fail("unexpected provider read"))
    assert read()["days"] == []
    assert read("bluesky")["posts"] is None
    assert read("youtube")["staleReason"] == "disabled"
    assert refresh("youtube")
    data = social_feed(NOW)
    assert "views" not in json.dumps(data)
    assert data["x"]["status"] == "unavailable"
    assert data["fresh"] == dict(mastodon=0, youtube=0, bluesky=0)


def test_cached_retry_stale_expiry_and_recovery(monkeypatch):
    calls = []
    def get(*args):
        calls.append(1)
        if len(calls) == 1:
            raise TagFeedError("source_error")
        return TAGS

    monkeypatch.setattr(worker, "_fetch", get)
    assert refresh() and refresh() and len(calls) == 2
    assert read()["status"] == "fresh"
    assert read(now=NOW + timedelta(hours=12))["status"] == "stale"
    assert read(now=NOW + timedelta(days=7))["days"] == []
    def offline(*args):
        raise TagFeedError("source_error")
    monkeypatch.setattr(worker, "_fetch", offline)
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp() + 21600)
    assert not refresh()
    assert read()["status"] == "stale" and read()["days"] == DAYS
    monkeypatch.setattr(worker, "_fetch", get)
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp() + 21900)
    assert refresh()
    assert read()["status"] == "fresh"


def test_provider_backoff_survives_restart_without_blocking_other_feeds(monkeypatch):
    monkeypatch.setattr(worker, "TAGS", {"MRBEAST": "mrbeast", "KAI": "kaicenat"})
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "atom")
    calls = []
    def get(provider, symbol, *args):
        calls.append((provider, symbol))
        if provider == "mastodon":
            raise TagFeedError("rate_limited", 600)
        return VIDEOS
    monkeypatch.setattr(worker, "_fetch", get)
    assert not refresh()
    reset_engine()
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp() + 599)
    assert not refresh()
    assert refresh("youtube")
    assert calls == [("mastodon", "MRBEAST"), ("youtube", "MRBEAST")]
    assert read()["staleReason"] == "rate_limited"


def test_provider_mode_and_secret_isolation(monkeypatch):
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "atom")
    monkeypatch.setenv("YOUTUBE_API_KEY", "private-key")
    calls = []
    def fetch(symbol, http, *, api_key):
        calls.append(api_key)
        return VIDEOS
    monkeypatch.setattr(worker, "fetch_channel", fetch)
    assert refresh("youtube")
    assert read("youtube")["videos"] == VIDEOS["videos"]
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "data_api")
    assert read("youtube")["videos"] == []
    assert refresh("youtube")
    assert calls == [None, "private-key"]
    assert "private-key" not in json.dumps(social_feed(NOW))
    assert read("youtube", NOW + timedelta(hours=2))["status"] == "stale"
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "off")
    assert refresh("youtube")
    with session_scope() as session:
        assert not session.get(SocialCache, ("youtube", "MRBEAST"))


def test_no_fallback_or_access_after_revocation(monkeypatch):
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "data_api")
    assert not refresh("youtube")
    assert read("youtube")["staleReason"] == "missing_key"
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp() + 3601)
    monkeypatch.setattr(worker, "_fetch", lambda *a: VIDEOS)
    assert refresh("youtube")
    with session_scope() as session:
        session.add(SocialCache(provider="youtube", symbol="KAI", mode="data_api",
                                snapshot=dict(VIDEOS, channelId="pinned"), checked=1, due=2000000000))
    monkeypatch.setattr(worker, "CHANNELS", {"MRBEAST": VIDEOS["channelId"], "KAI": "pinned"})

    def fail(*args):
        raise VideoFeedError("access_denied", 3600)
    monkeypatch.setattr(worker, "_fetch", fail)
    monkeypatch.setattr(worker.time, "time", lambda: NOW.timestamp() + 7202)
    assert not refresh("youtube")
    assert read("youtube")["videos"] == []
    assert read("youtube")["staleReason"] == "access_denied"
    with session_scope() as session:
        assert session.get(SocialCache, ("youtube", "KAI")).snapshot is None


@pytest.mark.parametrize("authors,accounts,state,direction", [
    ([11,12], [17,18], "confirmed", "up"),
    ([12,11], [17,15], "confirmed", "down"),
    ([10,10], [20,20], "confirmed", "flat"),
    ([10,11], [17,16], "disagree", None),
    ([10,11], [0,999], "single_source", None),
    ([0,12], [2,1], "insufficient", None),
])
def test_account_direction_requires_both_platforms(authors, accounts, state, direction):
    b = dict(status="fresh", daily=[dict(d, authors=a) for d,a in zip(DAYS[-2:],authors)])
    m = dict(status="fresh", days=[dict(d, accounts=a) for d,a in zip(DAYS[-2:],accounts)])
    out = signal(b, m, NOW.date())
    assert out["state"] == state and out["direction"] == direction
    assert signal(b, m, NOW.date() + timedelta(days=1))["state"] == "insufficient"
    assert signal(dict(b,status="stale"), m, NOW.date())["direction"] is None
    assert signal(dict(b,daily=b["daily"][-1:]), m, NOW.date())["direction"] is None


def test_mainstream_pilot_excludes_unused_collectors(monkeypatch):
    import beta
    import heatwave.social as social
    monkeypatch.setenv("HEATWAVE_COMMUNITY", "off")
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE", "atom")
    monkeypatch.setattr(social, "sky_feed", lambda *a: pytest.fail("Unexpected Bluesky read"))
    monkeypatch.setattr(social, "CHANNELS", worker.CHANNELS)
    monkeypatch.setattr(worker, "_fetch", lambda *args: VIDEOS)
    assert refresh("youtube")
    assert social_feed(NOW)["community"] is False
    assert read("youtube")["status"]=="fresh"
    client=beta.create_app().test_client()
    assert client.get("/social-ready").json["required"]=={"youtube":1}
    assert [v["name"] for v in client.get("/api/coverage").json["sources"]]==["Twitch","YouTube","Wikipedia"]
