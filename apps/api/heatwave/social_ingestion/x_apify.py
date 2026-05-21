from __future__ import annotations

from datetime import datetime, timezone

import requests

from heatwave.config import get_apify_token, get_scraper_timeout_seconds
from heatwave.social_ingestion.base import SocialSnapshot, missing


def fetch_x_apify_snapshot(username: str) -> SocialSnapshot:
    token = get_apify_token()
    if not token:
        return missing("x", "not_configured", "APIFY_TOKEN not set.")
    try:
        url = "https://api.apify.com/v2/acts/apidojo~twitter-scraper-lite/run-sync-get-dataset-items"
        payload = {"startUrls": [f"https://x.com/{username}"], "maxItems": 10}
        res = requests.post(url, params={"token": token}, json=payload, timeout=get_scraper_timeout_seconds())
        res.raise_for_status()
        items = res.json()
        followers = 0.0
        likes = comments = retweets = views = 0.0
        post_metrics = []
        for item in items:
            user = item.get("author") or item.get("user") or {}
            followers = max(followers, float(user.get("followers") or user.get("followersCount") or 0))
            metrics = {
                "post_id": str(item.get("id") or item.get("url") or ""),
                "likes": float(item.get("likeCount") or 0),
                "comments": float(item.get("replyCount") or 0),
                "retweets": float(item.get("retweetCount") or 0),
                "views": float(item.get("viewCount") or 0),
            }
            likes += metrics["likes"]
            comments += metrics["comments"]
            retweets += metrics["retweets"]
            views += metrics["views"]
            if metrics["post_id"]:
                post_metrics.append(metrics)
        if followers <= 0:
            return missing("x", "parse_error", "Apify returned no follower count.")
        return SocialSnapshot(
            platform="x",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=followers,
            likes_1h=likes,
            comments_1h=comments,
            mentions_1h=retweets,
            views_1h=views,
            source="x_apify",
            source_confidence=0.7,
            raw={"username": username, "source": "x_apify", "post_metrics": post_metrics},
        )
    except Exception as exc:
        return missing("x", "fetch_error", str(exc))
