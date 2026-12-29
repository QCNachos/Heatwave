"""Read-only coverage checks. No platform score or trade publication."""
from datetime import datetime
import os
import time

from flask import Blueprint
from sqlalchemy import select

from heatwave.db import session_scope
from heatwave.social import SocialCache, youtube_mode
from heatwave.streams import ROSTER, StreamState
from heatwave.video_feed import CHANNELS, PILOT_CHANNELS

bp = Blueprint("cohort", __name__)
PAIRS = {login: symbol or login.upper() for login, (_, _, symbol) in ROSTER.items()
         if symbol in CHANNELS or login.upper() in PILOT_CHANNELS}


def video_window(row, channel, now):
    if not row or row.mode != "atom":
        return "waiting", []
    data = row.snapshot
    if row.error or not data or data.get("channelId") != channel:
        return "unavailable", []
    end = int(datetime.fromisoformat(data["observedAt"]).timestamp())
    if not 0 <= now-end < 4200:
        return "stale", []
    stamps = data.get("basketTimes", [end])[-5:]
    if not stamps or stamps[-1] != end or not data["videos"]:
        return "incomplete", []
    if any(abs(b-a-3600)>180 for a,b in zip(stamps, stamps[1:])):
        return "poll gap", []
    totals = [0]*len(stamps)
    for video in data["videos"]:
        history = dict(data["observations"].get(video["id"], []))
        for i,stamp in enumerate(stamps):
            value = history.get(stamp)
            if type(value) is not int or value < 0:
                return "missing views", []
            totals[i] += value
    if any(b<a for a,b in zip(totals,totals[1:])):
        return "revision", []
    return ("complete" if len(stamps)==5 else f"{len(stamps)}/5"), stamps


def stream_window(row, account, now, stamps):
    if not row or row.account != account or not row.history:
        return "waiting"
    points = row.history
    if row.reason or not 0 <= now-points[-1]["at"] < 600:
        return "stale"
    if not points[-1]["session"]:
        return "offline"
    if points[-1]["check"] != "close":
        return "unconfirmed"
    if len(stamps)!=5:
        return "live"
    left = [i for i,p in enumerate(points) if p["at"]<=stamps[0]]
    right = [i for i,p in enumerate(points) if p["at"]>=stamps[-1]]
    if not left or not right:
        return "collecting"
    span = points[left[-1]:right[0]+1]
    if any(not p["session"] or p["session"]!=span[0]["session"] for p in span):
        return "interrupted"
    if any(p["check"]!="close" or p["viewers"] is None for p in span):
        return "unconfirmed"
    if any(not 0<b["at"]-a["at"]<=480 for a,b in zip(span,span[1:])):
        return "sample gap"
    return "complete"


@bp.get("/api/cohort")
def coverage():
    now = int(time.time())
    enabled = os.getenv("HEATWAVE_COHORT")=="on" and youtube_mode()=="atom"
    result = []
    with session_scope() as db:
        streams = {r.login:r for r in db.scalars(select(StreamState))}
        videos = {r.symbol:r for r in db.scalars(select(SocialCache).where(
            SocialCache.provider=="youtube"))} if enabled else {}
        for login, symbol in PAIRS.items():
            account,name,_ = ROSTER[login]
            channel = CHANNELS.get(symbol) or PILOT_CHANNELS[symbol]
            state, stamps = video_window(videos.get(symbol),channel,now) if enabled else ("disabled",[])
            twitch = stream_window(streams.get(login),account,now,stamps)
            result.append(dict(name=name, login=login, channel=channel, youtube=state,
                               twitch=twitch, matched=state==twitch=="complete",
                               end=stamps[-1] if stamps else None))
    return dict(enabled=enabled, asOf=now, creators=result), 200, {"Cache-Control":"no-store"}
