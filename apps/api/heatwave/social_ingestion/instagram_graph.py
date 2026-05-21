from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from heatwave.config import get_instagram_graph_config
from heatwave.social_ingestion.base import SocialSnapshot, missing


def fetch_instagram_snapshot() -> SocialSnapshot:
    cfg = get_instagram_graph_config()
    token = cfg["access_token"]
    business_account_id = cfg["business_account_id"]
    username = cfg["username"]
    version = cfg["api_version"] or "v20.0"
    if not token or not business_account_id or not username:
        return missing(
            "instagram",
            "missing_credentials",
            "Set INSTAGRAM_GRAPH_ACCESS_TOKEN, INSTAGRAM_BUSINESS_ACCOUNT_ID, RAIN_INSTAGRAM_USERNAME.",
        )

    url = f"https://graph.facebook.com/{version}/{business_account_id}"
    fields = (
        f"business_discovery.username({username})"
        "{followers_count,media_count,media.limit(12){like_count,comments_count,timestamp}}"
    )
    try:
        res = requests.get(url, params={"fields": fields, "access_token": token}, timeout=12)
        res.raise_for_status()
        payload: dict[str, Any] = res.json()
        discovery = payload.get("business_discovery") or {}
        followers = float(discovery.get("followers_count") or 0)
        media = ((discovery.get("media") or {}).get("data") or [])
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(hours=1)
        posts_1h = 0.0
        likes_1h = 0.0
        comments_1h = 0.0
        for item in media:
            ts_raw = item.get("timestamp")
            try:
                ts = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
            except Exception:
                ts = now
            if ts >= cutoff:
                posts_1h += 1
                likes_1h += float(item.get("like_count") or 0)
                comments_1h += float(item.get("comments_count") or 0)
        engagement_rate = (likes_1h + comments_1h) / followers if followers else 0.0
        return SocialSnapshot(
            platform="instagram",
            status="ok",
            timestamp_utc=now,
            followers=followers,
            posts_1h=posts_1h,
            likes_1h=likes_1h,
            comments_1h=comments_1h,
            engagement_rate=engagement_rate,
            raw=payload,
        )
    except Exception as e:
        return missing("instagram", "fetch_error", str(e))

