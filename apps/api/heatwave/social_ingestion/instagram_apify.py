from __future__ import annotations

from datetime import datetime, timezone

import requests

from heatwave.config import get_apify_token, get_scraper_timeout_seconds
from heatwave.social_ingestion.base import SocialSnapshot, missing


def fetch_instagram_apify_snapshot(username: str) -> SocialSnapshot:
    token = get_apify_token()
    if not token:
        return missing("instagram", "not_configured", "APIFY_TOKEN not set.")
    try:
        url = "https://api.apify.com/v2/acts/apify~instagram-profile-scraper/run-sync-get-dataset-items"
        payload = {"usernames": [username], "resultsLimit": 1}
        res = requests.post(url, params={"token": token}, json=payload, timeout=get_scraper_timeout_seconds())
        res.raise_for_status()
        items = res.json()
        item = items[0] if items else {}
        followers = float(item.get("followersCount") or item.get("followers") or 0)
        if followers <= 0:
            return missing("instagram", "parse_error", "Apify returned no follower count.")
        return SocialSnapshot(
            platform="instagram",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=followers,
            source="instagram_apify",
            source_confidence=0.7,
            raw={"username": username, "source": "instagram_apify", "item": item},
        )
    except Exception as exc:
        return missing("instagram", "fetch_error", str(exc))
