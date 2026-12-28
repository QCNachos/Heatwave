"""Count text mentions from Bluesky's public Jetstream v2 live tail.

Post and author keys are pseudonymous. No raw account, message or URL survives
a batch. Use one writer. The watermark and its counters commit together.
"""
from __future__ import annotations

import re
import time
import unicodedata
from collections import defaultdict
from datetime import UTC, datetime
from hashlib import sha256

from sqlalchemy import BigInteger, Boolean, Integer, String, delete, func, select
from sqlalchemy.orm import Mapped, mapped_column

from heatwave.db import get_engine, session_scope
from heatwave.models import Base

SOURCE = "https://bsky.network/docs/jetstream/"
DAY = 86400
MAX_SILENCE = 90
HISTORY_DAYS = 7
COMMIT = "network.bsky.jetstream.subscribeEvents#commit"
# Include unspaced hashtags. No raw first names, stock tickers or generic "speed".
_NAMES = {
    "MRBEAST": r"mr\.?\s*beast|jimmy\s+donaldson",
    "KAI": r"kai\s*cenat",
    "ISHOW": r"ishowspeed|i\s+show\s+speed",
    "RAIN": r"sophie\s*rain",
    "CLAV": r"braden\s*peters|clavicular",
    "ALIX": r"alix\s*earle",
    "BRECKIE": r"breckie\s*hill",
    "LIVVY": r"(?:livvy|olivia)\s*dunne",
    "NARA": r"nara\s*smith",
    "ADIN": r"adin\s*ross",
    "MIKAYLA": r"mikayla\s*nogueira",
    "CHARLI": r"charli\s*d'?amelio",
    "ADDISON": r"addison\s*rae",
    "EMMA": r"emma\s*chamberlain",
    "LOGAN": r"logan\s*paul",
    "JAKE": r"jake\s*paul",
    "BELLA": r"bella\s*poarch",
    "DIXIE": r"dixie\s*d'?amelio",
    "KSI": r"ksi|olajide\s*olatunji",
    "DUKE": r"duke\s*dennis",
}
_MATCH = re.compile(
    r"(?<![\w@])(?:" + "|".join(f"(?P<{key}>{pattern})" for key, pattern in _NAMES.items()) + r")(?!\w)"
)
_CONTEXT = {
    "clavicular": re.compile(r"\b(?:looksmax\w*|kick|streamer|livestream\w*|tiktok|influencer)\b"),
    "ksi": re.compile(r"\b(?:sidemen|youtube\w*|box(?:ing|er)|prime|misfits|logan\s*paul|jake\s*paul)\b"),
}


def mentions(text: str) -> set[str]:
    clean = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    clean = re.sub(r"(?:https?://|www\.|@)\S+", " ", clean)
    return {m.lastgroup for m in _MATCH.finditer(clean)
            if m[0] not in _CONTEXT or _CONTEXT[m[0]].search(clean)}


class SkyCursor(Base):
    __tablename__ = "sky_cursor"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seq: Mapped[int] = mapped_column(BigInteger)
    start: Mapped[int] = mapped_column(BigInteger)
    end: Mapped[int] = mapped_column(BigInteger)
    gaps: Mapped[int] = mapped_column(Integer)
    interrupted: Mapped[bool] = mapped_column(Boolean)


class SkyMention(Base):
    __tablename__ = "sky_mention"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    author: Mapped[str] = mapped_column(String(64))
    observed: Mapped[int] = mapped_column(BigInteger, index=True)


class SkyDay(Base):
    """UTC midnights with continuous coverage through the following midnight."""
    __tablename__ = "sky_day"
    start: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)


def init_sky():
    for table in (SkyCursor, SkyMention, SkyDay):
        table.__table__.create(get_engine(), checkfirst=True)


def resume_cursor() -> int | None:
    with session_scope() as session:
        row = session.get(SkyCursor, 1)
        return row.seq if row else None


def interrupted():
    with session_scope() as session:
        row = session.get(SkyCursor, 1)
        if row:
            row.interrupted = True


def _timestamp(value: str) -> int:
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("timezone required")
    return int(when.timestamp())


def _hash(key: str) -> str:
    return sha256(key.encode()).hexdigest()


def _track_record(event, at, changed, session):
    did, rkey, op = event["did"], event["rkey"], event["operation"]
    if not isinstance(did, str) or not did.startswith("did:") or not isinstance(rkey, str) or not rkey:
        raise ValueError("invalid record key")
    # A user can publish malformed content. Don't let one bad record wedge replay.
    record = event.get("record")
    matches = set()
    if (op != "delete" and isinstance(record, dict) and record.get("$type") == "app.bsky.feed.post"
            and isinstance(record.get("text"), str)):
        matches = mentions(record["text"])
    if not matches and op == "create":
        return
    key = _hash(did + "/" + rkey)
    original = None
    if op == "update" and matches:
        # Edits to known mentions keep their original observation day.
        if key in changed:
            symbols, _, observed = changed[key]
            original = observed if symbols else None
        else:
            original = session.scalar(select(SkyMention.observed).where(SkyMention.key == key))
    if original is None and matches:
        # Ignore old imports and implausible dates. Date by service clock,
        # not a timestamp the author controls.
        try:
            if not -30 <= at - _timestamp(record["createdAt"]) <= 900:
                matches.clear()
        except (ValueError, TypeError, KeyError, OverflowError):
            matches.clear()
    if matches or op != "create":
        changed[key] = (matches, _hash(did), at if original is None else original)


def ingest(events: list[dict], *, resumed: bool = False, reset: bool = False, now: int | None = None):
    """Commit one ordered batch. Missing the inclusive replay boundary breaks coverage."""
    now = int(time.time()) if now is None else now
    if not events:
        return
    with session_scope() as session:
        state = session.get(SkyCursor, 1)
        changed = {}
        for event in events:
            if event.get("$type") != COMMIT or event.get("collection") != "app.bsky.feed.post":
                raise ValueError("unexpected subscription")
            seq, op = event["seq"], event["operation"]
            if type(seq) is not int or seq < 1 or op not in {"create", "delete", "update"}:
                raise ValueError("bad commit")
            at = _timestamp(event["witnessedAt"])
            if at > now + 30:
                raise ValueError("future event")
            if not state:
                state = SkyCursor(id=1, seq=0, start=at, end=at, gaps=0, interrupted=False)
                session.add(state)
            lost_boundary = state.seq and (reset or (resumed and seq > state.seq))
            if reset:
                state.seq, reset = 0, False
            if seq >= state.seq:
                resumed = False
            if seq <= state.seq:
                continue
            # Filtering by collection makes sequence numbers sparse. Only a missing
            # replay boundary or an extended timestamp gap invalidates coverage.
            midnight = (at // DAY) * DAY
            if lost_boundary or at - state.end > MAX_SILENCE:
                state.start, state.gaps = at, state.gaps + 1
                # Older completed days remain queryable. Exclude prior observations
                # in the same second if a replay starts without the saved boundary.
                if at <= state.end:
                    session.execute(delete(SkyMention).where(SkyMention.observed >= at))
                    session.execute(delete(SkyDay).where(SkyDay.start > at - DAY))
                state.end = at
            elif state.start <= midnight - DAY and state.end < midnight:
                session.add(SkyDay(start=midnight - DAY))
            state.seq, state.end, state.interrupted = seq, max(at, state.end), False
            _track_record(event, at, changed, session)
        if changed:
            session.execute(delete(SkyMention).where(SkyMention.key.in_(list(changed))))
            session.add_all(SkyMention(key=k, symbol=s, author=a, observed=t)
                            for k, (symbols, a, t) in changed.items() for s in symbols)
        cutoff = now - (HISTORY_DAYS + 1) * DAY
        session.execute(delete(SkyMention).where(SkyMention.observed < cutoff))
        session.execute(delete(SkyDay).where(SkyDay.start < cutoff))


def _iso(t):
    return datetime.fromtimestamp(t, UTC).isoformat() if t is not None else None


def sky_feed(now: int | None = None) -> dict:
    now = int(time.time()) if now is None else now
    with session_scope() as session:
        row = session.get(SkyCursor, 1)
        until = row.end if row else None
        since = max(row.start, until - DAY) if row else None
        coverage = until - since if row else 0
        reason = None
        if not row:
            reason = "not_started"
        elif now - until >= HISTORY_DAYS * DAY:
            reason, coverage = "expired", 0
        elif row.interrupted:
            reason = "disconnected"
        elif not 0 <= now - until <= MAX_SILENCE:
            reason = "worker_idle"
        elif not coverage:
            reason = "warming_up"
        status = "unavailable" if not coverage else "stale" if reason else "fresh"
        rolling, days = {}, defaultdict(list)
        if row and coverage:
            counts = select(SkyMention.symbol, func.count(), func.count(func.distinct(SkyMention.author)))
            counts = counts.group_by(SkyMention.symbol)
            rolling = {s: (n, a) for s, n, a in session.execute(counts.where(
                SkyMention.observed >= row.start, SkyMention.observed > until - DAY, SkyMention.observed <= until))}
            midnight = (until // DAY) * DAY
            completed = select(SkyDay.start).where(
                SkyDay.start >= max(midnight - HISTORY_DAYS * DAY, now - (HISTORY_DAYS + 1) * DAY),
                SkyDay.start < midnight,
            ).order_by(SkyDay.start)
            for start in session.scalars(completed):
                daily = {s: (n, a) for s, n, a in session.execute(counts.where(
                    SkyMention.observed >= start, SkyMention.observed < start + DAY))}
                for symbol in _NAMES:
                    posts, authors = daily.get(symbol, (0, 0))
                    days[symbol].append(dict(date=_iso(start)[:10], authors=authors, posts=posts))
        result = {}
        for symbol in _NAMES:
            n, a = rolling.get(symbol, (0, 0)) if coverage else (None, None)
            result[symbol] = dict(status=status, since=_iso(since), until=_iso(until),
                                  posts=n, authors=a, sourceUrl=SOURCE,
                                  coverageSeconds=coverage, gapCount=row.gaps if row else 0,
                                  staleReason=reason, daily=days[symbol])
        return result
