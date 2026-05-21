from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from heatwave.config import get_rolling_posts_lookback, get_scraper_timeout_seconds, get_youtube_api_key
from heatwave.social_ingestion.base import SocialSnapshot, missing


_BASE = "https://www.googleapis.com/youtube/v3"


def _resolve_channel_id(handle: str | None, channel_id: str | None, key: str) -> str | None:
    if channel_id:
        return channel_id
    if not handle:
        return None
    h = handle.lstrip("@")
    res = requests.get(
        f"{_BASE}/channels",
        params={"part": "id", "forHandle": f"@{h}", "key": key},
        timeout=get_scraper_timeout_seconds(),
    )
    res.raise_for_status()
    items = (res.json() or {}).get("items") or []
    if items:
        return items[0].get("id")
    res = requests.get(
        f"{_BASE}/search",
        params={"part": "snippet", "type": "channel", "q": h, "maxResults": 1, "key": key},
        timeout=get_scraper_timeout_seconds(),
    )
    res.raise_for_status()
    items = (res.json() or {}).get("items") or []
    if items:
        return ((items[0] or {}).get("snippet") or {}).get("channelId") or (items[0] or {}).get("id", {}).get("channelId")
    return None


def fetch_youtube_snapshot(channel_id: str | None = None, handle: str | None = None) -> SocialSnapshot:
    key = get_youtube_api_key()
    if not key:
        return missing("youtube", "not_configured", "YOUTUBE_API_KEY not set.")
    if not channel_id and not handle:
        return missing("youtube", "not_configured", "YouTube channel id or handle required.")
    try:
        cid = _resolve_channel_id(handle, channel_id, key)
        if not cid:
            return missing("youtube", "parse_error", f"Could not resolve YouTube channel for handle={handle}.")
        ch_res = requests.get(
            f"{_BASE}/channels",
            params={"part": "statistics,contentDetails", "id": cid, "key": key},
            timeout=get_scraper_timeout_seconds(),
        )
        ch_res.raise_for_status()
        ch_payload: dict[str, Any] = ch_res.json()
        items = ch_payload.get("items") or []
        if not items:
            return missing("youtube", "parse_error", "channels.list returned no items.")
        stats = (items[0] or {}).get("statistics") or {}
        followers = float(stats.get("subscriberCount") or 0.0)
        total_views = float(stats.get("viewCount") or 0.0)
        video_count = float(stats.get("videoCount") or 0.0)

        lookback = max(1, min(get_rolling_posts_lookback(), 25))
        search_res = requests.get(
            f"{_BASE}/search",
            params={
                "part": "id",
                "channelId": cid,
                "type": "video",
                "order": "date",
                "maxResults": lookback,
                "key": key,
            },
            timeout=get_scraper_timeout_seconds(),
        )
        search_res.raise_for_status()
        ids = [
            ((it or {}).get("id") or {}).get("videoId")
            for it in (search_res.json() or {}).get("items") or []
        ]
        ids = [v for v in ids if v]
        post_metrics: list[dict] = []
        likes_1h = comments_1h = views_1h = 0.0
        posts_1h = 0.0
        if ids:
            vid_res = requests.get(
                f"{_BASE}/videos",
                params={
                    "part": "statistics,snippet",
                    "id": ",".join(ids),
                    "key": key,
                },
                timeout=get_scraper_timeout_seconds(),
            )
            vid_res.raise_for_status()
            now = datetime.now(timezone.utc)
            cutoff = now - timedelta(hours=1)
            for v in (vid_res.json() or {}).get("items") or []:
                vstats = (v.get("statistics") or {})
                snippet = (v.get("snippet") or {})
                published_at_raw = snippet.get("publishedAt") or ""
                try:
                    published_at = datetime.fromisoformat(published_at_raw.replace("Z", "+00:00"))
                except Exception:
                    published_at = now
                metrics = {
                    "post_id": v.get("id"),
                    "likes": float(vstats.get("likeCount") or 0.0),
                    "comments": float(vstats.get("commentCount") or 0.0),
                    "views": float(vstats.get("viewCount") or 0.0),
                    "retweets": 0.0,
                    "published_at": published_at_raw,
                }
                post_metrics.append(metrics)
                if published_at >= cutoff:
                    posts_1h += 1.0
                    likes_1h += metrics["likes"]
                    comments_1h += metrics["comments"]
                    views_1h += metrics["views"]
        engagement_rate = (likes_1h + comments_1h) / followers if followers else 0.0
        return SocialSnapshot(
            platform="youtube",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=followers,
            posts_1h=posts_1h,
            likes_1h=likes_1h,
            comments_1h=comments_1h,
            views_1h=views_1h,
            mentions_1h=0.0,
            engagement_rate=engagement_rate,
            source="youtube_data_api_v3",
            source_confidence=0.95,
            raw={
                "channel_id": cid,
                "handle": handle,
                "source": "youtube_data_api_v3",
                "total_views": total_views,
                "video_count": video_count,
                "post_metrics": post_metrics,
            },
        )
    except Exception as exc:
        return missing("youtube", "fetch_error", str(exc))
