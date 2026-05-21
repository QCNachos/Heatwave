from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from heatwave.config import get_x_api_config
from heatwave.social_ingestion.base import SocialSnapshot, missing


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def fetch_x_snapshot() -> SocialSnapshot:
    cfg = get_x_api_config()
    token = cfg["bearer_token"]
    username = cfg["username"]
    if not token or not username:
        return missing("x", "missing_credentials", "Set X_BEARER_TOKEN and RAIN_X_USERNAME.")

    now = datetime.now(timezone.utc)
    try:
        user_res = requests.get(
            f"https://api.x.com/2/users/by/username/{username}",
            params={"user.fields": "public_metrics"},
            headers=_headers(token),
            timeout=12,
        )
        user_res.raise_for_status()
        user_payload: dict[str, Any] = user_res.json()
        user = user_payload.get("data") or {}
        metrics = user.get("public_metrics") or {}
        followers = float(metrics.get("followers_count") or 0)
        user_id = user.get("id")

        tweets_payload: dict[str, Any] = {}
        posts_1h = 0.0
        likes_1h = 0.0
        comments_1h = 0.0
        mentions_1h = 0.0
        if user_id:
            tweets_res = requests.get(
                f"https://api.x.com/2/users/{user_id}/tweets",
                params={
                    "max_results": 10,
                    "tweet.fields": "created_at,public_metrics",
                    "exclude": "retweets,replies",
                },
                headers=_headers(token),
                timeout=12,
            )
            tweets_res.raise_for_status()
            tweets_payload = tweets_res.json()
            cutoff = now - timedelta(hours=1)
            for item in tweets_payload.get("data") or []:
                try:
                    ts = datetime.fromisoformat(str(item.get("created_at")).replace("Z", "+00:00"))
                except Exception:
                    ts = now
                if ts >= cutoff:
                    posts_1h += 1
                    pm = item.get("public_metrics") or {}
                    likes_1h += float(pm.get("like_count") or 0)
                    comments_1h += float(pm.get("reply_count") or 0)
                    mentions_1h += float(pm.get("quote_count") or 0) + float(pm.get("retweet_count") or 0)

        engagement_rate = (likes_1h + comments_1h + mentions_1h) / followers if followers else 0.0
        return SocialSnapshot(
            platform="x",
            status="ok",
            timestamp_utc=now,
            followers=followers,
            posts_1h=posts_1h,
            likes_1h=likes_1h,
            comments_1h=comments_1h,
            mentions_1h=mentions_1h,
            engagement_rate=engagement_rate,
            raw={"user": user_payload, "tweets": tweets_payload},
        )
    except Exception as e:
        return missing("x", "fetch_error", str(e))

