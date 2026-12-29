import json
import stat
from concurrent.futures import ThreadPoolExecutor

import pytest
from flask import Flask
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from heatwave import waitlist
from heatwave.db import get_engine, reset_engine, session_scope
from heatwave.waitlist import WaitlistEntry

URL = "/api/waitlist"
SIGNUP = {"email": "person+beta@example.org", "consent": True, "website": ""}


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'waitlist.db'}")
    monkeypatch.delenv("WAITLIST_TRUST_PROXY", raising=False)
    reset_engine()
    WaitlistEntry.__table__.create(get_engine())
    app = Flask(__name__)
    app.testing = True
    app.register_blueprint(waitlist.bp)
    yield app
    reset_engine()


def _entries():
    with session_scope() as session:
        return session.execute(select(
            WaitlistEntry.email,
            WaitlistEntry.consented_at_utc,
            WaitlistEntry.consent_version,
        )).all()


def test_normalized_idempotent_signup_and_no_public_list(app):
    client = app.test_client()
    first = client.post(URL, json={**SIGNUP, "email": " Person+Beta@EXAMPLE.org "})
    assert first.status_code == 200 and first.json == {"ok": True}
    assert first.headers["Cache-Control"] == "no-store"
    saved = _entries()
    assert len(saved) == 1
    assert saved[0].email == SIGNUP["email"]
    assert saved[0].consent_version == "beta-invites-v1"
    assert client.post(URL, json=SIGNUP).json == first.json
    assert _entries() == saved
    assert client.get(URL).status_code == 405
    assert client.delete(URL).status_code == 405
    assert client.get(URL + "/export").status_code == 404


def test_concurrent_submissions(app):
    def submit(_):
        with app.test_client() as client:
            return client.post(URL, json=SIGNUP).json

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(submit, range(4))) == [{"ok": True}] * 4
    assert len(_entries()) == 1


@pytest.mark.parametrize("email", [
    "", None, 42, ["a@b.co"], "a@b", "a..b@example.org", "a@-bad.org", "a@bad-.org",
    "a@example..org", "@example.org", "m@n@p.com", "a@example.org\n", "a b@example.org",
    "x" * 65 + "@example.org", "a@" + "x" * 64 + ".com", "a@127.0.0.1",
])
def test_invalid_address(app, email):
    result = app.test_client().post(URL, json={**SIGNUP, "email": email})
    assert result.status_code == 400 and result.json == {"error": "invalid_email"}
    assert not _entries()


def test_requires_consent_and_bounded_json(app):
    client = app.test_client()
    for consent in [False, None, "true", 1]:
        result = client.post(URL, json={**SIGNUP, "consent": consent})
        assert result.status_code == 400 and result.json == {"error": "consent_required"}
    assert client.post(URL, data=SIGNUP).status_code == 400
    for raw in ["[]", "{", "null", b"\xff"]:
        assert client.post(URL, data=raw, content_type="application/json").status_code == 400
    assert client.post(URL, json={**SIGNUP, "extra": "x" * 2048}).status_code == 413
    assert not _entries()


def test_honeypot_does_not_collect_email(app):
    result = app.test_client().post(URL, json={**SIGNUP, "website": "spam"})
    assert result.status_code == 200 and result.json == {"ok": True}
    assert not _entries()


def test_rate_limit_window_and_proxy_trust(app, monkeypatch):
    client = app.test_client()
    now = 1_000
    monkeypatch.setattr(waitlist, "monotonic", lambda: now)

    def attempt(forwarded):
        return client.post(URL, json={}, headers={"X-Forwarded-For": forwarded})

    for index in range(10):
        assert attempt(f"192.0.2.{index}").status_code == 400
    blocked = attempt("192.0.2.42")
    assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "600"
    monkeypatch.setenv("WAITLIST_TRUST_PROXY", "true")
    for index in range(10):
        assert attempt(f"192.0.2.{index}, 192.0.2.42").status_code == 400
    assert attempt("192.0.2.33, 192.0.2.42").status_code == 429
    assert attempt("192.0.2.42, 192.0.2.33").status_code == 400
    now += 600
    assert attempt("192.0.2.42").status_code == 400


def test_process_limit_and_recovery(app, monkeypatch):
    now = 1_000
    monkeypatch.setattr(waitlist, "monotonic", lambda: now)
    client = app.test_client()
    for i in range(30):
        assert client.post(URL, json={}, environ_overrides={"REMOTE_ADDR": f"192.0.2.{i}"}).status_code == 400
    assert client.post(URL, json=SIGNUP).status_code == 429
    now += 1
    assert client.post(URL, json=SIGNUP).status_code == 200


def test_storage_error_is_private_and_retryable(app, monkeypatch, caplog):
    def fail(email):
        raise SQLAlchemyError(email)

    monkeypatch.setattr(waitlist, "_save", fail)
    result = app.test_client().post(URL, json=SIGNUP)
    assert result.status_code == 503 and result.json == {"error": "storage_unavailable"}
    assert SIGNUP["email"] not in caplog.text
    assert not _entries()


def test_operator_export_and_deletion(app, tmp_path):
    app.test_client().post(URL, json=SIGNUP)
    runner = app.test_cli_runner()
    destination = tmp_path / "consent.jsonl"
    args = ["waitlist", "export", str(destination)]
    result = runner.invoke(args=args)
    assert result.exit_code == 0 and SIGNUP["email"] not in result.output
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600
    record = json.loads(destination.read_text())
    assert record["email"] == SIGNUP["email"]
    assert record["consentedAt"].endswith("Z")
    assert record["consentVersion"] == "beta-invites-v1"
    assert runner.invoke(args=args).exit_code != 0
    assert json.loads(destination.read_text()) == record

    args = ["waitlist", "delete"]
    assert runner.invoke(args=args, input=SIGNUP["email"] + "\nn\n").exit_code != 0
    assert len(_entries()) == 1
    result = runner.invoke(args=args, input=SIGNUP["email"] + "\ny\n")
    assert result.exit_code == 0 and SIGNUP["email"] not in result.output
    assert not _entries()
