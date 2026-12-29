import json
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from websockets.exceptions import InvalidStatus
from websockets.http11 import Response

import sky_worker
from heatwave.attention import ARTICLES
from heatwave.db import reset_engine
from heatwave.sky_feed import (
    COMMIT, DAY, ingest, init_sky, interrupted, mentions, resume_cursor, sky_feed,
)

START = int(datetime(2026, 1, 1, tzinfo=UTC).timestamp())


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "sky.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    reset_engine()
    init_sky()
    init_sky()
    yield path
    reset_engine()


def _iso(second):
    return datetime.fromtimestamp(START + second, UTC).isoformat()


def commit(second, text="ordinary post", *, did="did:plc:sample123", key=None, op="create", age=0):
    payload = {
        "$type": COMMIT, "collection": "app.bsky.feed.post", "seq": 10 * second + 1000,
        "operation": op, "did": did, "rkey": key or str(second), "witnessedAt": _iso(second),
    }
    if op != "delete":
        payload["record"] = {"$type": "app.bsky.feed.post", "createdAt": _iso(second - age), "text": text}
    return payload


def test_aliases():
    assert mentions("Mr. Beast, MRBEAST #KaiCenat, Kai Cenat and #SophieRain") == {"MRBEAST", "KAI", "RAIN"}
    assert mentions("Dixie D’Amelio met #CharliDAmelio and Olivia Dunne") == {"DIXIE", "CHARLI", "LIVVY"}
    assert mentions("The Kick streamer Clavicular with KSI and #LoganPaul") == {"CLAV", "LOGAN", "KSI"}
    assert not mentions("KAI, RAIN and SPEED. The clavicular joint. Stress in ksi.")
    assert not mentions("XMrBeastX https://example.com/mrbeast @jakepaul.bsky.social")


def test_missing_coverage_differs_from_zero(db):
    assert set(sky_feed()) == set(ARTICLES)
    assert sky_feed()["KAI"]["posts"] is None
    ingest([commit(1)], now=START + 1)
    assert sky_feed(START + 1)["KAI"]["status"] == "unavailable"
    ingest([commit(11)], now=START + 11)
    row = sky_feed(START + 11)["KAI"]
    assert row["status"] == "fresh" and row["posts"] == row["authors"] == 0
    assert (row["since"], row["until"], row["coverageSeconds"]) == (_iso(1), _iso(11), 10)
    assert sky_feed(START + 102)["KAI"]["staleReason"] == "worker_idle"
    interrupted()
    assert sky_feed(START + 11)["KAI"]["staleReason"] == "disconnected"
    expired = sky_feed(START + 8 * DAY)["KAI"]
    assert expired["status"] == "unavailable" and expired["posts"] is None


def test_replay_updates_deletes_and_privacy(db):
    post = commit(1, "unique content #KaiCenat Kai Cenat and Mr Beast", key="private-key")
    second = commit(2, "Kai Cenat")
    third = commit(3, "#KaiCenat", did="did:plc:another")
    ingest([post, second, second], now=START + 2)
    interrupted()
    reset_engine()
    ingest([second, third], resumed=True, now=START + 3)
    rows = sky_feed(START + 3)
    assert rows["KAI"]["posts"] == 3 and rows["KAI"]["authors"] == 2
    assert rows["MRBEAST"]["posts"] == 1
    assert rows["KAI"]["gapCount"] == 0 and rows["KAI"]["status"] == "fresh"
    for fragment in (b"unique content", b"private-key", b"did:plc:sample123", b"did:plc:another"):
        assert fragment not in db.read_bytes()
    edit = commit(4, "new name #SophieRain", key="private-key", op="update")
    deleted = commit(5, key="2", op="delete")
    ingest([edit, edit, deleted, deleted], now=START + 5)
    rows = sky_feed(START + 5)
    assert rows["MRBEAST"]["posts"] == 0
    assert rows["KAI"]["posts"] == rows["RAIN"]["posts"] == 1
    ingest([commit(6, key="private-key", op="update")], now=START + 6)
    assert sky_feed(START + 6)["RAIN"]["posts"] == 0


def test_malformed_batch_rolls_back_but_bad_user_content_and_old_imports_are_ignored(db):
    ingest([commit(0)], now=START)
    with pytest.raises(ValueError):
        ingest([commit(1, "MrBeast"), commit(50)], now=START + 2)
    assert resume_cursor() == commit(0)["seq"]
    bad = commit(3, "MrBeast")
    bad["record"]["createdAt"] = "missing"
    ingest([commit(1, None), commit(2, "MrBeast", age=3600), bad, commit(4)], now=START + 4)
    assert resume_cursor() == commit(4)["seq"]
    assert sky_feed(START + 4)["MRBEAST"]["posts"] == 0


def test_missing_boundary_and_silence_restart_window(db):
    ingest([commit(1, "MrBeast"), commit(2)], now=START + 2)
    ingest([commit(4), commit(10)], resumed=True, now=START + 10)
    row = sky_feed(START + 10)["MRBEAST"]
    assert row["posts"] == 0 and row["coverageSeconds"] == 6 and row["gapCount"] == 1
    ingest([commit(120), commit(125)], now=START + 125)
    row = sky_feed(START + 125)["MRBEAST"]
    assert row["coverageSeconds"] == 5 and row["gapCount"] == 2


def test_only_complete_days_and_edits_keep_original_time(db):
    ingest([commit(t) for t in range(60, DAY * 2 - 30, 60)] + [
        commit(DAY * 2 - 15, "Kai Cenat"), commit(DAY * 2),
    ], now=START + 2 * DAY)
    ingest([commit(t) for t in range(DAY * 2 + 60, DAY * 2 + 1200, 60)] + [
        commit(2 * DAY + 1200, "MrBeast", key=str(DAY * 2 - 15), op="update", age=1215),
    ], now=START + 2 * DAY + 1200)
    rows = sky_feed(START + 2 * DAY + 1200)
    assert rows["KAI"]["coverageSeconds"] == DAY
    assert rows["MRBEAST"]["daily"] == [dict(date="2026-01-02", posts=1, authors=1)]
    assert rows["KAI"]["daily"] == [dict(date="2026-01-02", posts=0, authors=0)]
    ingest([commit(3 * DAY), commit(3 * DAY + 1)], now=START + 3 * DAY + 1)
    row = sky_feed(START + 3 * DAY + 1)["MRBEAST"]
    assert row["daily"] == rows["MRBEAST"]["daily"]
    assert row["posts"] == 0 and row["gapCount"] == 1


def test_older_than_seven_days_is_not_returned(db):
    for day in range(10):
        ingest([commit(day * DAY + t, "Sophie Rain" if t == 60 else "") for t in range(0, DAY, 60)],
               now=START + (day + 1) * DAY)
    row = sky_feed(START + 10 * DAY)["RAIN"]
    assert [d["date"] for d in row["daily"]] == [f"2026-01-{i:02}" for i in range(3, 10)]
    assert all(d["posts"] == d["authors"] == 1 for d in row["daily"])


def test_rolling_day_excludes_expired_second_and_counts_distinct_authors(db):
    ingest([commit(t, "Jake Paul" if t in (0, 60, DAY) else "")
            for t in range(0, DAY + 1, 60)], now=START + DAY)
    row = sky_feed(START + DAY)["JAKE"]
    assert row["posts"] == 2 and row["authors"] == 1
    assert row["daily"] == [dict(date="2026-01-01", posts=2, authors=1)]


@pytest.mark.parametrize("expired", [True, False])
def test_worker_handles_expired_or_future_cursor(db, monkeypatch, expired):
    ingest([commit(99, "MrBeast"), commit(100)], now=START + 100)
    clock = MagicMock()
    clock.monotonic.return_value = 0
    clock.sleep.side_effect = lambda n: setattr(clock.monotonic, "return_value", n)
    fake = MagicMock()
    frames = [commit(1), commit(2)]
    if not expired:
        frames.insert(0, {"$type": sky_worker.INFO, "name": "FutureCursor"})

    def recv(**kwargs):
        frame = frames.pop(0)
        if not frames:
            clock.monotonic.return_value = 10
        return json.dumps({"payload": frame})

    fake.__enter__.return_value.recv.side_effect = recv
    error = InvalidStatus(Response(400, "Bad Request", {}, body=b'{"error":"CursorTooOld"}'))
    connect = MagicMock(side_effect=[error, fake] if expired else [fake])
    monkeypatch.setattr(sky_worker, "connect", connect)
    monkeypatch.setattr(sky_worker, "time", clock)
    monkeypatch.setattr("heatwave.sky_feed.time.time", lambda: START + 2)
    sky_worker.run(seconds=10)
    assert f"cursor={commit(100)['seq']}" in connect.call_args_list[0].args[0]
    if expired:
        assert "cursor" not in connect.call_args.args[0]
    row = sky_feed(START + 2)["MRBEAST"]
    assert row["gapCount"] == 1 and row["coverageSeconds"] == 1
    assert row["status"] == "fresh" and row["posts"] == 0
