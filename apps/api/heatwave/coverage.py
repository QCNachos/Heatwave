"""Report collection health separately from the presence of activity."""
from datetime import UTC, datetime

from flask import Blueprint

from heatwave.attention import attention_feed
from heatwave.discussion import SOURCES
from heatwave.social import social_feed, youtube_mode
from heatwave.streams import stream_feed

bp = Blueprint("coverage", __name__)


def _summary(name, rows, active, label, *, disabled=False):
    fresh = [r for r in rows if r["status"]=="fresh"]
    stale = sum(r["status"]=="stale" for r in rows)
    observations = [r.get("observedAt") or r.get("updatedAt") or r.get("until") for r in fresh]
    return dict(name=name, total=len(rows), fresh=len(fresh), stale=stale, disabled=disabled,
                active=sum(bool(active(r)) for r in fresh) if fresh else None, label=label,
                oldestCurrent=min(filter(None,observations),default=None))


@bp.get("/api/coverage")
def coverage():
    now = datetime.now(UTC)
    streams = stream_feed(int(now.timestamp()))["channels"]
    for row in streams:
        if row["history"]:
            row["observedAt"] = datetime.fromtimestamp(row["history"][-1]["at"],UTC).isoformat()
    social = social_feed(now)
    profiles = social["creators"]
    def source(name):
        return [c[name] for c in profiles]

    items = [
        _summary("Twitch",streams,lambda r:r["history"][-1]["session"],"live channels"),
        _summary("YouTube",[r for r in source("youtube") if r["channelId"]],
                 lambda r:any(v["views"] is not None for v in r["videos"]),"with video counts",
                 disabled=youtube_mode()=="off"),
        _summary("Bluesky",source("bluesky"),lambda r:r["posts"],"with mentions · up to 24h"),
        _summary("Mastodon",source("mastodon"),lambda r:any(d["uses"] for d in r["days"]),"with tag uses · 6d"),
    ]
    titles = dict(peertube="PeerTube",dailymotion="Dailymotion",lemmy="Lemmy",hackernews="Hacker News")
    for name in SOURCES:
        items.append(_summary(titles[name],[c["coverage"][name] for c in profiles],
                              lambda r:r["count"],"with matches · 90d sample"))
    if not social["community"]:
        items = items[:2]
    else:
        items.append(_summary("Wikipedia",attention_feed()["markets"],lambda r:r["views"],"with views · daily"))
    return dict(sources=items,asOf=now.isoformat(timespec="seconds")),200,{"Cache-Control":"public, max-age=30"}
