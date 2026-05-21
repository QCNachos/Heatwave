from __future__ import annotations

import re
from datetime import datetime, timezone

from heatwave.config import get_rolling_posts_lookback
from heatwave.social_ingestion.http import get_public_html
from heatwave.social_ingestion.parsing import compact_number, meta_content


def parse_instagram_post(markup: str) -> dict:
    desc = meta_content(markup, "og:description") or ""
    likes = 0.0
    comments = 0.0
    likes_match = re.search(r"([0-9.,]+[KkMmBb]?)\s+likes", desc, flags=re.I)
    comments_match = re.search(r"([0-9.,]+[KkMmBb]?)\s+comments", desc, flags=re.I)
    if likes_match:
        likes = compact_number(likes_match.group(1))
    if comments_match:
        comments = compact_number(comments_match.group(1))
    return {"likes": likes, "comments": comments, "views": 0.0, "retweets": 0.0}


def fetch_instagram_post_metrics(slugs: list[str]) -> list[dict]:
    out: list[dict] = []
    observed_at = datetime.now(timezone.utc).isoformat()
    for slug in slugs[: get_rolling_posts_lookback()]:
        try:
            markup = get_public_html(f"https://www.instagram.com/p/{slug}/")
            metrics = parse_instagram_post(markup)
            out.append({"post_id": slug, "observed_at": observed_at, **metrics})
        except Exception:
            continue
    return out
