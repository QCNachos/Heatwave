from __future__ import annotations

from datetime import datetime, timezone

import requests

from heatwave.config import get_apify_token, get_scraper_timeout_seconds, get_tiktok_apify_actor
from heatwave.social_ingestion.base import SocialSnapshot, missing


def fetch_tiktok_apify_snapshot(username: str) -> SocialSnapshot:
    token = get_apify_token()
    if not token:
        return missing("tiktok", "not_configured", "APIFY_TOKEN not set.")
    actor = get_tiktok_apify_actor()
    try:
        url = f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"
        payload = {
            "profiles": [username],
            "resultsPerPage": 12,
            "shouldDownloadVideos": False,
            "shouldDownloadCovers": False,
            "shouldDownloadSubtitles": False,
            "shouldDownloadSlideshowImages": False,
        }
        res = requests.post(
            url,
            params={"token": token, "format": "json", "clean": "true"},
            json=payload,
            timeout=max(get_scraper_timeout_seconds(), 30.0),
        )
        res.raise_for_status()
        items = res.json() if res.text else []
        followers = 0.0
        likes = comments = views = shares = 0.0
        post_metrics: list[dict] = []
        for item in items:
            author = item.get("authorMeta") or item.get("author") or {}
            f = float(author.get("fans") or author.get("followerCount") or 0.0)
            if f > followers:
                followers = f
            metrics = {
                "post_id": str(item.get("id") or item.get("videoUrl") or ""),
                "likes": float(item.get("diggCount") or item.get("likeCount") or 0.0),
                "comments": float(item.get("commentCount") or 0.0),
                "views": float(item.get("playCount") or item.get("viewCount") or 0.0),
                "retweets": float(item.get("shareCount") or 0.0),
            }
            likes += metrics["likes"]
            comments += metrics["comments"]
            views += metrics["views"]
            shares += metrics["retweets"]
            if metrics["post_id"]:
                post_metrics.append(metrics)
        if followers <= 0:
            return missing("tiktok", "parse_error", "Apify returned no follower count.")
        engagement_rate = (likes + comments) / followers if followers else 0.0
        return SocialSnapshot(
            platform="tiktok",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=followers,
            likes_1h=likes,
            comments_1h=comments,
            views_1h=views,
            mentions_1h=shares,
            engagement_rate=engagement_rate,
            source="tiktok_apify",
            source_confidence=0.7,
            raw={"username": username, "source": "tiktok_apify", "post_metrics": post_metrics, "actor": actor},
        )
    except Exception as exc:
        return missing("tiktok", "fetch_error", str(exc))
