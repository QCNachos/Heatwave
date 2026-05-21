from __future__ import annotations

import re
from datetime import datetime, timezone

from heatwave.config import get_nitter_instances, get_rolling_posts_lookback
from heatwave.social_ingestion.base import SocialSnapshot, missing
from heatwave.social_ingestion.http import get_public_html
from heatwave.social_ingestion.parsing import compact_number


def parse_nitter_profile(markup: str) -> dict:
    followers = 0.0
    follower_match = re.search(r'<li[^>]*>\s*<span[^>]*class="profile-stat-num"[^>]*>([^<]+)</span>\s*Followers', markup, re.I)
    if not follower_match:
        follower_match = re.search(r"([0-9.,]+[KkMmBb]?)\s+Followers", markup)
    if follower_match:
        followers = compact_number(follower_match.group(1))
    tweets: list[dict] = []
    for block in re.findall(r'<div class="timeline-item[^"]*"[\s\S]*?</div>\s*</div>', markup)[: get_rolling_posts_lookback()]:
        link_match = re.search(r'href="/[^/]+/status/([0-9]+)"', block)
        if not link_match:
            continue
        nums = [compact_number(x) for x in re.findall(r'<span class="tweet-stat">[^0-9<]*([0-9.,]+[KkMmBb]?)', block)]
        comments = nums[0] if len(nums) > 0 else 0.0
        retweets = nums[1] if len(nums) > 1 else 0.0
        likes = nums[2] if len(nums) > 2 else 0.0
        tweets.append({"post_id": link_match.group(1), "likes": likes, "comments": comments, "retweets": retweets, "views": 0.0})
    return {"followers": followers, "tweets": tweets}


def fetch_x_nitter_snapshot(username: str) -> SocialSnapshot:
    errors: list[str] = []
    for base in get_nitter_instances():
        try:
            markup = get_public_html(f"{base}/{username}")
            parsed = parse_nitter_profile(markup)
            if parsed["followers"] <= 0:
                errors.append(f"{base}: no followers parsed")
                continue
            tweets = parsed["tweets"]
            return SocialSnapshot(
                platform="x",
                status="ok",
                timestamp_utc=datetime.now(timezone.utc),
                followers=parsed["followers"],
                likes_1h=sum(t["likes"] for t in tweets),
                comments_1h=sum(t["comments"] for t in tweets),
                mentions_1h=sum(t["retweets"] for t in tweets),
                source="x_nitter_pool",
                raw={"username": username, "source_url": base, "post_metrics": tweets},
            )
        except Exception as exc:
            errors.append(f"{base}: {exc}")
    return missing("x", "fetch_error", "; ".join(errors) or "No Nitter instance configured.")
