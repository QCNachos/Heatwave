from __future__ import annotations

from datetime import datetime, timezone

from heatwave.social_ingestion.base import SocialSnapshot, missing
from heatwave.social_ingestion.http import get_html_with_proxy_fallback
from heatwave.social_ingestion.instagram_public_html import parse_instagram_profile


_SOURCE_CONFIDENCE = {"direct": 0.55, "scrapingbee": 0.8, "scraperapi": 0.78}


def fetch_instagram_proxy_snapshot(username: str) -> SocialSnapshot:
    """Instagram public profile via direct → ScrapingBee → ScraperAPI fallback chain.

    Used to bypass the IG login wall that hits direct fetches from cloud IPs.
    """
    try:
        markup, src = get_html_with_proxy_fallback(
            f"https://www.instagram.com/{username}/",
            render_js=False,
        )
    except Exception as exc:
        return missing("instagram", "fetch_error", str(exc))
    parsed = parse_instagram_profile(markup)
    if parsed["followers"] <= 0:
        return missing("instagram", "parse_error", f"Could not parse IG follower count via {src}.")
    return SocialSnapshot(
        platform="instagram",
        status="ok",
        timestamp_utc=datetime.now(timezone.utc),
        followers=parsed["followers"],
        posts_1h=0.0,
        source=f"instagram_proxy_{src}",
        source_confidence=_SOURCE_CONFIDENCE.get(src, 0.6),
        raw={
            "username": username,
            "posts_total": parsed["posts_total"],
            "post_slugs": parsed["post_slugs"],
            "proxy_source": src,
        },
    )
