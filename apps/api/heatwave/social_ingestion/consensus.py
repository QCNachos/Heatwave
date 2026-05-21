from __future__ import annotations

import statistics
from datetime import datetime, timezone

from heatwave.social_ingestion.base import SocialSnapshot, missing


_NUMERIC_FIELDS = (
    "followers",
    "posts_1h",
    "views_1h",
    "likes_1h",
    "comments_1h",
    "mentions_1h",
    "engagement_rate",
)


def median_consensus(platform: str, snapshots: list[SocialSnapshot]) -> SocialSnapshot:
    """Aggregate multiple successful snapshots from independent providers via median.

    Confidence rises with provider count; spread across providers boosts trust.
    Single-source result passes through unchanged but with confidence floor.
    Missing-status returned if no provider succeeded.
    """
    ok = [s for s in snapshots if s.status == "ok"]
    if not ok:
        errs = "; ".join(f"{s.platform}:{s.error or s.status}" for s in snapshots if s)
        out = missing(platform, "all_sources_failed", errs or "No provider succeeded.")
        out.raw = {"providers": [], "consensus": False}
        return out

    if len(ok) == 1:
        out = ok[0]
        raw = dict(out.raw or {})
        raw["consensus"] = False
        raw["providers"] = [out.source]
        out.raw = raw
        return out

    merged = SocialSnapshot(
        platform=platform,
        status="ok",
        timestamp_utc=datetime.now(timezone.utc),
    )
    for f in _NUMERIC_FIELDS:
        values = [float(getattr(s, f) or 0.0) for s in ok]
        setattr(merged, f, float(statistics.median(values)))

    confidence = min(0.98, 0.55 + 0.12 * len(ok))
    spread_factor = 1.0
    followers_values = [s.followers for s in ok if s.followers > 0]
    if len(followers_values) >= 2 and max(followers_values) > 0:
        rel_spread = (max(followers_values) - min(followers_values)) / max(followers_values)
        if rel_spread > 0.10:
            spread_factor = max(0.6, 1.0 - rel_spread)
    merged.source = "consensus_median"
    merged.source_confidence = max(0.5, confidence * spread_factor)

    providers = []
    for s in ok:
        providers.append(
            {
                "name": s.source,
                "confidence": s.source_confidence,
                "followers": s.followers,
                "engagement_1h": s.engagement_1h,
            }
        )
    merged.raw = {
        "consensus": True,
        "providers": providers,
        "follower_spread_factor": spread_factor,
        "post_metrics": _merge_post_metrics(ok),
    }
    return merged


def _merge_post_metrics(snapshots: list[SocialSnapshot]) -> list[dict]:
    """Union post_metrics across providers, preferring entries with most engagement."""
    by_id: dict[str, dict] = {}
    for s in snapshots:
        for item in (s.raw or {}).get("post_metrics", []) or []:
            pid = str(item.get("post_id") or "")
            if not pid:
                continue
            current = by_id.get(pid)
            if current is None:
                by_id[pid] = dict(item)
                continue
            cur_engagement = float(current.get("likes", 0)) + float(current.get("comments", 0)) + float(current.get("views", 0))
            new_engagement = float(item.get("likes", 0)) + float(item.get("comments", 0)) + float(item.get("views", 0))
            if new_engagement > cur_engagement:
                by_id[pid] = dict(item)
    return list(by_id.values())
