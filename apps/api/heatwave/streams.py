"""Public Twitch observations via two third-party services. No app credentials."""
from datetime import UTC, datetime
import re
import time

from flask import Blueprint
from sqlalchemy import BigInteger, JSON, String, select
from sqlalchemy.orm import Mapped, mapped_column

from heatwave.db import get_engine, session_scope
from heatwave.discussion import FeedError, read, number
from heatwave.models import Base

bp = Blueprint("streams", __name__)
# Twitch login -> numeric ID, display name, optional existing Heatwave market.
ROSTER = {
    "kaicenat": ("641972806", "Kai Cenat", "KAI"),
    "adinross": ("59299632", "Adin Ross", "ADIN"),
    "ishowspeed": ("220476955", "IShowSpeed", "ISHOW"),
    "duke": ("117583640", "Duke Dennis", "DUKE"),
    "clavicular": ("1300710707", "Clavicular", "CLAV"),
    "xqc": ("71092938", "xQc", None),
    "pokimane": ("44445592", "Pokimane", None),
    "jynxzi": ("411377640", "Jynxzi", None),
    "caseoh_": ("267160288", "CaseOh", None),
    "ninja": ("19571641", "Ninja", None),
    "hasanabi": ("207813352", "HasanAbi", None),
    "ibai": ("83232866", "Ibai", None),
    "caedrel": ("92038375", "Caedrel", None),
    "papaplatte": ("50985620", "Papaplatte", None),
    "tarik": ("36340781", "tarik", None),
    "shroud": ("37402112", "shroud", None),
    "summit1g": ("26490481", "summit1g", None),
    "loltyler1": ("51496027", "Tyler1", None),
    "squeezie": ("52130765", "Squeezie", None),
    "gotaga": ("24147592", "Gotaga", None),
    "kamet0": ("27115917", "Kameto", None),
    "etoiles": ("85800130", "Étoiles", None),
    "domingo": ("40063341", "Domingo", None),
    "zerator": ("41719107", "ZeratoR", None),
    "aminematue": ("407388596", "AmineMaTue", None),
    "agent00": ("90222258", "Agent 00", None),
    "fanum": ("139251406", "Fanum", None),
    "yourragegaming": ("36926489", "YourRAGE", None),
    "stableronaldo": ("246450563", "Stable Ronaldo", None),
    "lacy": ("494543675", "Lacy", None),
    "jasontheween": ("107117952", "JasonTheWeen", None),
    "extraemily": ("517475551", "ExtraEmily", None),
    "qtcinderella": ("247808909", "QTCinderella", None),
    "ironmouse": ("175831187", "Ironmouse", None),
    "elmariana": ("496795673", "ElMariana", None),
    "rubius": ("39276140", "Rubius", None),
    "auronplay": ("459331509", "AuronPlay", None),
    "thegrefg": ("48878319", "TheGrefg", None),
    "gaules": ("181077473", "Gaules", None),
    "alanzoka": ("38244180", "Alanzoka", None),
    "fps_shaka": ("49207184", "SHAKA", None),
    "trymacs": ("64342766", "Trymacs", None),
    "ohnepixel": ("43683025", "OhnePixel", None),
    "emiru": ("91067577", "Emiru", None),
    "jinnytty": ("159498717", "Jinnytty", None),
}
IVR = "https://api.ivr.fi/v2/twitch/user?login="
DEC = "https://decapi.me/twitch/viewercount/"
DAY = 86400
INTERVAL = 300


class StreamState(Base):
    __tablename__ = "stream_state"
    login: Mapped[str] = mapped_column(String(30), primary_key=True)
    account: Mapped[str] = mapped_column(String(30))
    sampled: Mapped[int] = mapped_column(BigInteger)
    due: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    history: Mapped[list] = mapped_column(JSON)
    secondary_due: Mapped[int] = mapped_column(BigInteger, default=0)


def init_streams():
    StreamState.__table__.create(get_engine(), checkfirst=True)


def parse_channel(login, rows, now):
    if not isinstance(rows, list):
        raise FeedError()
    matches = [r for r in rows if isinstance(r,dict) and r.get("login") == login]
    if not matches:
        raise FeedError("missing_channel")
    if len(matches) != 1 or matches[0].get("id") != ROSTER[login][0]:
        raise FeedError("identity_mismatch")
    row = matches[0]
    if row.get("banned") is not False or "stream" not in row:
        raise FeedError("channel_unavailable")
    stream = row["stream"]
    data = dict(at=now, followers=number(row.get("followers")), viewers=None, session=None,
                started=None, check="offline", secondary=None)
    if stream is not None:
        if (not isinstance(stream,dict) or stream.get("type") != "live"
                or not re.fullmatch(r"[1-9][0-9]{0,22}", str(stream.get("id")))):
            raise FeedError("invalid_stream")
        try:
            start = datetime.fromisoformat(stream["createdAt"])
            if not start.tzinfo or not 0 < start.timestamp() <= now+30:
                raise ValueError()
        except (KeyError, TypeError, ValueError, OSError, OverflowError):
            raise FeedError("invalid_stream_time") from None
        viewers = number(stream.get("viewersCount"))
        if viewers is None:
            raise FeedError("viewers_missing")
        data.update(viewers=viewers, session=str(stream["id"]), started=int(start.timestamp()), check="single")
    return data


def compare(point, login, raw):
    # DecAPI may cache for five minutes. Never average or substitute its count.
    if raw.lower() == f"{login} is offline":
        point["check"] = "diverged"
    elif re.fullmatch(r"[0-9]{1,12}", raw):
        point["secondary"] = other = int(raw)
        point["check"] = "close" if abs(other - point["viewers"]) <= max(20, point["viewers"] * .15) else "diverged"


def save(login, now, point=None, reason=None, delay=0, secondary_due=0):
    account = ROSTER[login][0]
    with session_scope() as session:
        row = session.get(StreamState, login)
        if not row:
            row = StreamState(login=login, history=[], account=account)
            session.add(row)
        if account != row.account or reason == "identity_mismatch":
            row.history, row.account = [], account
        history = [p for p in row.history if now-DAY < p["at"] < now]
        row.history = history + ([point] if point else [])
        row.sampled, row.reason, row.due = now, reason, now + max(INTERVAL, delay)
        row.secondary_due = secondary_due


def refresh_streams(http, pause=time.sleep):
    now = int(time.time())
    with session_scope() as session:
        cache = {r.login: (r.due, r.secondary_due, r.reason) for r in session.scalars(select(StreamState))}
    secondary_due = max((c[1] for c in cache.values()),default=0)
    keys = [k for k in ROSTER if cache.get(k,(0,))[0] <= now]
    failed = any(c[2] for k,c in cache.items() if k not in keys)
    # Up to nine identities per batch. A rate limit applies to the entire provider.
    for offset in range(0,len(keys),9):
        batch = keys[offset:offset+9]
        try:
            rows = read(http, IVR + ",".join(batch), max_age=300)
        except FeedError as exc:
            failed = True
            for login in keys[offset:] if exc.retry_after else batch:
                save(login,int(time.time()),reason=exc.reason,delay=exc.retry_after,secondary_due=secondary_due)
            if exc.retry_after:
                break
            continue
        at = int(time.time())
        for login in batch:
            try:
                point = parse_channel(login, rows, at)
            except FeedError as exc:
                save(login, at, reason=exc.reason, secondary_due=secondary_due)
                failed = True
                continue
            if point["session"] and at >= secondary_due:
                try:
                    compare(point,login,read(http, DEC + login, limit=512, as_text=True, max_age=300))
                except FeedError as exc:
                    if exc.retry_after:
                        secondary_due = int(time.time()) + exc.retry_after
                pause(.5)
            save(login,at,point,secondary_due=secondary_due)
    return not failed


def stream_feed(now=None):
    now = int(time.time()) if now is None else now
    channels = []
    with session_scope() as session:
        rows = {row.login:row for row in session.scalars(select(StreamState))}
        for login, (account,name,symbol) in ROSTER.items():
            row = rows.get(login)
            history = [p for p in row.history if 0 <= now-p["at"] < DAY] if row and row.account == account else []
            point = history[-1] if history else None
            reason = row.reason if row else "not_started"
            if not reason and (not point or now-point["at"] >= 2*INTERVAL):
                reason = "worker_idle"
            # Keep the exact follower range while compressing offline runs on the wire.
            # An offline transition voids an open call even if the stream restarts.
            compact = [p for i,p in enumerate(history) if p["session"] or not i or
                       history[i-1]["session"] or i == len(history)-1]
            channels.append(dict(login=login, name=name, symbol=symbol, account=account,
                                 status="unavailable" if not point else "stale" if reason else "fresh",
                                 reason=reason, history=compact))
    return dict(asOf=now, channels=channels, interval=INTERVAL)


@bp.get("/api/streams")
def public():
    return stream_feed(), 200, {"Cache-Control":"public, max-age=15"}


@bp.get("/api/live")
def summary():
    data = stream_feed()
    current = [c for c in data["channels"] if c["status"] == "fresh"]
    live = sorted((dict(login=c["login"], name=c["name"], viewers=c["history"][-1]["viewers"],
                        at=c["history"][-1]["at"])
                   for c in current if c["history"][-1]["session"]),
                  key=lambda c: -c["viewers"])
    return dict(asOf=data["asOf"], current=len(current), total=len(data["channels"]),
                live=live), 200, {"Cache-Control":"public, max-age=30"}


@bp.get("/streams-ready")
def ready():
    channels = stream_feed()["channels"]
    current = [c for c in channels if c["status"] == "fresh"]
    live = [c for c in current if c["history"][-1]["session"]]
    compared = sum(c["history"][-1]["check"] == "close" for c in live)
    healthy = len(current)==len(channels) and compared==len(live)
    return dict(current=len(current), total=len(channels), live=len(live), agreeing=compared), 200 if healthy else 503
