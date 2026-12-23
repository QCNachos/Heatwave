"""Opt-in beta invitations, with offline operator access only."""

from __future__ import annotations

import json
import os
import re
from collections import OrderedDict, deque
from datetime import datetime, timezone
from ipaddress import ip_address
from math import ceil
from pathlib import Path
from threading import Lock
from time import monotonic

import click
from flask import Blueprint, current_app, request
from sqlalchemy import DateTime, String, delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, mapped_column

from heatwave.db import session_scope
from heatwave.models import Base

bp = Blueprint("waitlist", __name__, url_prefix="/api")
_MAX_BODY = 2048
_CLIENT_REQUESTS = 10
_WINDOW_SECONDS = 600
_GLOBAL_PER_SECOND = 30


class WaitlistEntry(Base):
    __tablename__ = "beta_waitlist"

    email: Mapped[str] = mapped_column(String(254), primary_key=True)
    consented_at_utc: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    consent_version: Mapped[str] = mapped_column(String(32), default="beta-invites-v1")


# Conventional unquoted ASCII mailboxes. Do not strip plus tags or provider-specific dots.
_LOCAL = re.compile(r"[a-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64}")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def _email(value: object) -> str | None:
    if not isinstance(value, str) or not value.isascii():
        return None
    email = value.strip(" ").lower()
    local, _, domain = email.partition("@")
    if len(email) > 254 or not _LOCAL.fullmatch(local):
        return None
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return None
    labels = domain.split(".")
    if len(labels) < 2 or not all(_LABEL.fullmatch(label) for label in labels):
        return None
    tld = labels[-1]
    if len(tld) < 2 or not (tld.isalpha() or tld.startswith("xn--")):
        return None
    return email


class _Throttle:
    """Bounded per-process limits for the single-worker beta deployment."""

    def __init__(self) -> None:
        self.lock = Lock()
        self.clients: OrderedDict[int, tuple[float, int]] = OrderedDict()
        self.recent: deque[float] = deque()

    def retry_after(self, key: int) -> int:
        with self.lock:
            now = monotonic()
            while self.clients and next(iter(self.clients.values()))[0] <= now:
                self.clients.popitem(last=False)
            expires, count = self.clients.get(key, (now + _WINDOW_SECONDS, 0))
            if count >= _CLIENT_REQUESTS:
                return ceil(expires - now)
            while self.recent and self.recent[0] <= now - 1:
                self.recent.popleft()
            if len(self.recent) >= _GLOBAL_PER_SECOND:
                return 1
            self.recent.append(now)
            self.clients[key] = (expires, count + 1)
            if len(self.clients) > 4096:
                self.clients.popitem(last=False)
            return 0


@bp.record_once
def _configure(state):
    state.app.extensions["waitlist_throttle"] = _Throttle()


def _client_key() -> int:
    address = request.remote_addr or "unknown"
    # Enable only when a trusted proxy appends the peer IP and blocks direct API access.
    if os.getenv("WAITLIST_TRUST_PROXY", "").lower() == "true" and request.access_route:
        try:
            address = str(ip_address(request.access_route[-1]))
        except ValueError:
            pass
    return hash(address)  # Temporary process-local bucket, never written to the DB.


def _save(email: str) -> None:
    try:
        with session_scope() as session:
            session.add(WaitlistEntry(
                email=email,
                consented_at_utc=datetime.now(timezone.utc).replace(tzinfo=None),
            ))
    except IntegrityError:
        # The primary key handles concurrent submissions. Preserve original consent.
        with session_scope() as session:
            if session.get(WaitlistEntry, email) is None:
                raise


@bp.after_request
def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.post("/waitlist")
def join():
    retry = current_app.extensions["waitlist_throttle"].retry_after(_client_key())
    if retry:
        return {"error": "rate_limited"}, 429, {"Retry-After": str(retry)}
    if not request.is_json:
        return {"error": "invalid_json"}, 400
    raw = request.stream.read(_MAX_BODY + 1)
    if len(raw) > _MAX_BODY:
        return {"error": "payload_too_large"}, 413
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return {"error": "invalid_json"}, 400
    if not isinstance(data, dict):
        return {"error": "invalid_json"}, 400
    if data.get("website"):
        return {"ok": True}
    if data.get("consent") is not True:
        return {"error": "consent_required"}, 400
    email = _email(data.get("email"))
    if not email:
        return {"error": "invalid_email"}, 400
    try:
        _save(email)
    except SQLAlchemyError:
        # Do not log SQL parameters or the exception, which can contain the address.
        current_app.logger.warning("Beta signup storage unavailable")
        return {"error": "storage_unavailable"}, 503
    return {"ok": True}


@bp.cli.command("export")
@click.argument("destination", type=click.Path(path_type=Path, dir_okay=False))
def export_entries(destination: Path):
    """Write a new private JSON Lines file. Never print email addresses."""
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError as exc:
        raise click.ClickException("Choose a new file in a writable private directory.") from exc
    count = 0
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output, session_scope() as session:
            query = select(WaitlistEntry).order_by(WaitlistEntry.consented_at_utc)
            for row in session.scalars(query.execution_options(yield_per=500)):
                output.write(json.dumps({
                    "email": row.email,
                    "consentedAt": row.consented_at_utc.isoformat() + "Z",
                    "consentVersion": row.consent_version,
                }) + "\n")
                count += 1
    except (OSError, SQLAlchemyError):
        destination.unlink(missing_ok=True)
        raise click.ClickException("Export failed.") from None
    click.echo(f"Exported {count} signups.")


@bp.cli.command("delete")
def delete_entry():
    """Remove a signup. Keep the address out of shell history and terminal output."""
    email = _email(click.prompt("Email", hide_input=True))
    if not email:
        raise click.ClickException("Invalid email.")
    click.confirm("Permanently delete this signup?", abort=True)
    try:
        with session_scope() as session:
            removed = session.execute(delete(WaitlistEntry).where(WaitlistEntry.email == email))
    except SQLAlchemyError:
        raise click.ClickException("Deletion failed.") from None
    click.echo("Signup deleted." if removed.rowcount else "No matching signup.")
