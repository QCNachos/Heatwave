from __future__ import annotations

import re
from datetime import datetime, timezone

from heatwave.social_ingestion.base import SocialSnapshot, missing
from heatwave.social_ingestion.http import get_public_html
from heatwave.social_ingestion.parsing import compact_number, meta_content, unique


def parse_instagram_profile(markup: str) -> dict:
    desc = meta_content(markup, "og:description") or ""
    followers = 0.0
    posts = 0.0
    follower_match = re.search(r"([0-9.,]+[KkMmBb]?)\s+Followers", desc)
    posts_match = re.search(r"([0-9.,]+[KkMmBb]?)\s+Posts", desc)
    if follower_match:
        followers = compact_number(follower_match.group(1))
    if posts_match:
        posts = compact_number(posts_match.group(1))
    slugs = unique(re.findall(r'/(?:p|reel)/([A-Za-z0-9_-]+)', markup))
    return {"followers": followers, "posts_total": posts, "post_slugs": slugs}


def fetch_instagram_public_snapshot(username: str) -> SocialSnapshot:
    try:
        markup = get_public_html(f"https://www.instagram.com/{username}/")
        parsed = parse_instagram_profile(markup)
        if parsed["followers"] <= 0:
            return missing("instagram", "parse_error", "Could not parse Instagram follower count.")
        return SocialSnapshot(
            platform="instagram",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=parsed["followers"],
            posts_1h=0.0,
            source="instagram_public_html",
            raw={"username": username, "posts_total": parsed["posts_total"], "post_slugs": parsed["post_slugs"]},
        )
    except Exception as exc:
        return missing("instagram", "fetch_error", str(exc))
