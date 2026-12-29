"""Public read model. No network requests, private identifiers or trading side effects."""
from datetime import UTC, datetime, timedelta
import os

from flask import Blueprint
from sqlalchemy import JSON, BigInteger, String, select
from sqlalchemy.orm import Mapped, mapped_column

from heatwave.attention import ARTICLES, NAMES
from heatwave.db import get_engine, session_scope
from heatwave.models import Base
from heatwave.discussion import SOURCES, QUERIES, WINDOW, LIMITS, search_url
from heatwave.sky_feed import init_sky, sky_feed
from heatwave.tag_feed import TAGS
from heatwave.streams import ROSTER
from heatwave.video_feed import CHANNELS

bp = Blueprint("social", __name__)
INTERVALS = {"mastodon": 6 * 3600, "youtube": 3600, **dict.fromkeys(SOURCES, 6 * 3600)}
MAX_AGE = 7 * 86400
MIN_ACCOUNTS = 10
TWITCH = {info[2]: login for login, info in ROSTER.items() if info[2]}


class SocialCache(Base):
    __tablename__ = "social_cache"
    provider: Mapped[str] = mapped_column(String(16), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    mode: Mapped[str] = mapped_column(String(16))
    snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    checked: Mapped[int] = mapped_column(BigInteger)
    due: Mapped[int] = mapped_column(BigInteger)
    error: Mapped[str | None] = mapped_column(String(40), nullable=True)
    cooldown: Mapped[int] = mapped_column(BigInteger, default=0)


def init_social():
    SocialCache.__table__.create(get_engine(), checkfirst=True)
    init_sky()


def community_enabled():
    return os.getenv("HEATWAVE_COMMUNITY", "on") != "off"


def youtube_mode():
    mode = os.getenv("HEATWAVE_YOUTUBE_MODE", "off")
    return mode if mode in ("atom", "data_api") else "off"


def _iso(t):
    return datetime.fromtimestamp(t, UTC).isoformat() if t else None


def _read(rows, provider, symbol, now):
    tags = provider == "mastodon"
    if provider in SOURCES:
        mode, identity = "public", QUERIES[symbol]
    else:
        mode = "public" if tags else youtube_mode()
        identity = TAGS.get(symbol) if tags else CHANNELS.get(symbol)
    result = dict(status="unavailable", mode=mode, observedAt=None, checkedAt=None,
                  staleReason=None, sourceUrl=None)
    if provider in SOURCES:
        result.update(query=identity, count=None, latest=[], days={}, windowDays=WINDOW, examined=None,
                      limit=LIMITS[provider], sourceUrl=search_url(provider,symbol))
    elif tags:
        result.update(tag=identity, days=[], sourceUrl=f"https://mastodon.social/api/v1/tags/{identity}")
    else:
        result.update(channelId=identity, channelName=None, videos=[],
                      sourceUrl=f"https://www.youtube.com/channel/{identity}" if identity else None)
    row = rows.get((provider, symbol))
    if not identity:
        return dict(result, staleReason="unmapped")
    if mode == "off":
        return dict(result, staleReason="disabled")
    if not row or row.mode != mode:
        return dict(result, staleReason="not_started")
    result["checkedAt"] = _iso(row.checked)
    data = row.snapshot
    if not data or data.get("query" if provider in SOURCES else "tag" if tags else "channelId") != identity:
        return dict(result, staleReason=row.error or "missing")
    age = (now - datetime.fromisoformat(data["observedAt"])).total_seconds()
    if age < 0 or age >= MAX_AGE:
        return dict(result, staleReason="expired")
    reason = row.error
    if not reason and age >= INTERVALS[provider] * 2:
        reason = "worker_idle"
    if tags and not reason and data["days"][-1]["date"] != (now.date() - timedelta(days=1)).isoformat():
        reason = "awaiting_daily_update"
    if provider == "youtube" and "observations" in data:
        cutoff = int(now.timestamp()) - 86400
        data = dict(data)
        data.pop("basketTimes", None)
        data = dict(data, observations={key: [p for p in points if p[0] >= cutoff]
                                        for key, points in data["observations"].items()})
    return dict(result, **data, status="stale" if reason else "fresh", staleReason=reason)


def signal(sky, tag, today):
    """Compare daily account counts within each source, never add audiences.

    Each source gets one vote if yesterday AND the day before have enough
    observations. Only return a common direction if the two agree.
    """
    dates = [(today - timedelta(days=i)).isoformat() for i in (2, 1)]
    changes = {}
    for source, feed, field, count in (("bluesky", sky, "daily", "authors"),
                                      ("mastodon", tag, "days", "accounts")):
        pair = feed[field][-2:]
        if (feed["status"] == "fresh" and [d["date"] for d in pair] == dates
                and min(d[count] for d in pair) >= MIN_ACCOUNTS):
            changes[source] = pair[1][count] - pair[0][count]
    directions = {"up" if v > 0 else "down" if v < 0 else "flat" for v in changes.values()}
    state = ("insufficient" if not changes else "single_source" if len(changes) == 1 else
             "disagree" if len(directions) > 1 else "confirmed")
    return dict(state=state, direction=next(iter(directions)) if state == "confirmed" else None,
                accountChanges=changes, dates=dates, minAccounts=MIN_ACCOUNTS)


def social_feed(now=None):
    now = now or datetime.now(UTC)
    community = community_enabled()
    sky = sky_feed(int(now.timestamp())) if community else {}
    creators = []
    with session_scope() as session:
        rows = {(r.provider, r.symbol): r for r in session.scalars(select(SocialCache))}
        for symbol in ARTICLES:
            cache = rows if community else {}
            tag = _read(cache, "mastodon", symbol, now)
            blue = sky[symbol] if community else dict(status="unavailable", staleReason="disabled",
                    since=None, until=None, sourceUrl=None, coverageSeconds=0, gapCount=0,
                    authors=None, posts=None, daily=[])
            if not community:
                tag["staleReason"] = "disabled"
            creators.append(dict(symbol=symbol, name=NAMES[symbol], bluesky=blue, mastodon=tag,
                                 twitchLogin=TWITCH.get(symbol),
                                 coverage={p: _read(cache, p, symbol, now) for p in SOURCES},
                                 youtube=_read(rows, "youtube", symbol, now),
                                 signal=signal(blue, tag, now.date())))
    return dict(asOf=now.isoformat(timespec="seconds"), creators=creators, community=community,
                x=dict(status="unavailable", reason="requires_paid_access"),
                searchFresh={p: sum(c["coverage"][p]["status"] == "fresh" for c in creators) for p in SOURCES},
                fresh={p: sum(c[p]["status"] == "fresh" for c in creators)
                       for p in ("mastodon", "bluesky", "youtube")})


@bp.get("/api/social")
def public_feed():
    return social_feed(), 200, {"Cache-Control": "public, max-age=15"}


@bp.get("/social-ready")
def social_ready():
    data = social_feed()
    total = len(data["creators"])
    required = {"bluesky": total, "mastodon": len(TAGS)} if data["community"] else {}
    if youtube_mode() != "off":
        required["youtube"] = len(CHANNELS)
    ok = bool(required) and all(data["fresh"][p] == n for p, n in required.items())
    return dict(fresh=data["fresh"], required=required, searchFresh=data["searchFresh"],
                confirmed=sum(c["signal"]["state"] == "confirmed" for c in data["creators"])), 200 if ok else 503
