from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.models import SocialPostObservation


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def record_post_metrics(
    session: Session,
    symbol: str,
    platform: str,
    post_id: str,
    observed_at: datetime,
    likes: float = 0.0,
    comments: float = 0.0,
    views: float = 0.0,
    retweets: float = 0.0,
    raw: dict[str, Any] | None = None,
) -> SocialPostObservation:
    row = SocialPostObservation(
        market_symbol=symbol.upper(),
        platform=platform,
        post_id=post_id,
        observed_at=_utc(observed_at),
        likes=max(0.0, float(likes)),
        comments=max(0.0, float(comments)),
        views=max(0.0, float(views)),
        retweets=max(0.0, float(retweets)),
        raw_json=json.dumps(raw or {}, default=str),
    )
    session.add(row)
    session.flush()
    return row


def _latest_at_or_before(
    rows: list[SocialPostObservation], post_id: str, cutoff: datetime
) -> SocialPostObservation | None:
    candidates = [r for r in rows if r.post_id == post_id and _utc(r.observed_at) <= cutoff]
    if not candidates:
        return None
    return max(candidates, key=lambda r: _utc(r.observed_at))


def rolling_window(
    session: Session,
    symbol: str,
    platform: str,
    window: str = "1h",
    now: datetime | None = None,
) -> dict[str, float]:
    now = _utc(now or datetime.now(timezone.utc))
    delta = timedelta(hours=24 if window == "24h" else 1)
    earliest = now - (delta * 2)
    rows = list(
        session.scalars(
            select(SocialPostObservation)
            .where(
                SocialPostObservation.market_symbol == symbol.upper(),
                SocialPostObservation.platform == platform,
                SocialPostObservation.observed_at >= earliest,
            )
            .order_by(SocialPostObservation.observed_at.asc())
        )
    )
    post_ids = sorted({r.post_id for r in rows})
    likes = comments = views = retweets = 0.0
    prev_likes = prev_comments = prev_views = prev_retweets = 0.0
    for post_id in post_ids:
        current = _latest_at_or_before(rows, post_id, now)
        previous = _latest_at_or_before(rows, post_id, now - delta)
        older = _latest_at_or_before(rows, post_id, now - (delta * 2))
        if current is not None and previous is not None:
            likes += max(0.0, current.likes - previous.likes)
            comments += max(0.0, current.comments - previous.comments)
            views += max(0.0, current.views - previous.views)
            retweets += max(0.0, current.retweets - previous.retweets)
        if previous is not None and older is not None:
            prev_likes += max(0.0, previous.likes - older.likes)
            prev_comments += max(0.0, previous.comments - older.comments)
            prev_views += max(0.0, previous.views - older.views)
            prev_retweets += max(0.0, previous.retweets - older.retweets)
    total = likes + comments + retweets + views
    previous_total = prev_likes + prev_comments + prev_retweets + prev_views
    return {
        "likes": likes,
        "comments": comments,
        "views": views,
        "retweets": retweets,
        "engagement": total,
        "previous_engagement": previous_total,
        "delta_vs_previous": total - previous_total,
        "post_count": float(len(post_ids)),
    }
