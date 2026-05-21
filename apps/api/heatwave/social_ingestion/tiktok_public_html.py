from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from heatwave.social_ingestion.base import SocialSnapshot, missing
from heatwave.social_ingestion.http import get_public_html


_SIGI_RE = re.compile(
    r'<script[^>]*id="SIGI_STATE"[^>]*>(.*?)</script>',
    re.DOTALL,
)
_RSC_USER_RE = re.compile(
    r'"userInfo":\s*\{[^{}]*"user":\s*(\{.*?\}),\s*"stats":\s*(\{.*?\})',
    re.DOTALL,
)


def parse_tiktok_profile(markup: str) -> dict:
    """Parse SIGI_STATE blob (legacy) or RSC `userInfo` blob (current TikTok web)."""
    sigi = _SIGI_RE.search(markup)
    followers = 0.0
    likes_total = 0.0
    video_count = 0.0
    if sigi:
        try:
            data = json.loads(sigi.group(1))
            user_module = data.get("UserModule", {})
            stats = list((user_module.get("stats") or {}).values())
            if stats:
                s = stats[0]
                followers = float(s.get("followerCount") or 0.0)
                likes_total = float(s.get("heartCount") or 0.0)
                video_count = float(s.get("videoCount") or 0.0)
        except Exception:
            pass
    if followers <= 0:
        m = _RSC_USER_RE.search(markup)
        if m:
            try:
                stats = json.loads(m.group(2))
                followers = float(stats.get("followerCount") or 0.0)
                likes_total = float(stats.get("heartCount") or 0.0)
                video_count = float(stats.get("videoCount") or 0.0)
            except Exception:
                pass
    return {"followers": followers, "likes_total": likes_total, "video_count": video_count}


def fetch_tiktok_public_snapshot(username: str) -> SocialSnapshot:
    handle = username.lstrip("@")
    try:
        markup = get_public_html(f"https://www.tiktok.com/@{handle}")
        parsed = parse_tiktok_profile(markup)
        if parsed["followers"] <= 0:
            return missing("tiktok", "parse_error", "Could not parse TikTok follower count.")
        return SocialSnapshot(
            platform="tiktok",
            status="ok",
            timestamp_utc=datetime.now(timezone.utc),
            followers=parsed["followers"],
            source="tiktok_public_html",
            source_confidence=0.55,
            raw={"username": handle, "source": "tiktok_public_html", **parsed},
        )
    except Exception as exc:
        return missing("tiktok", "fetch_error", str(exc))
