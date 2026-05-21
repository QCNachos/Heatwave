from datetime import datetime, timezone

from heatwave.social_ingestion.base import SocialSnapshot
from heatwave.social_ingestion.consensus import median_consensus


def _ok(platform: str, source: str, followers: float, likes: float = 0.0, conf: float = 0.7) -> SocialSnapshot:
    return SocialSnapshot(
        platform=platform,
        status="ok",
        timestamp_utc=datetime.now(timezone.utc),
        followers=followers,
        likes_1h=likes,
        source=source,
        source_confidence=conf,
        raw={"source": source, "post_metrics": [{"post_id": "p1", "likes": likes, "comments": 0, "views": 0, "retweets": 0}]},
    )


def test_median_consensus_two_providers_uses_median_followers():
    a = _ok("instagram", "instagram_public_html", 1_000_000, likes=5_000)
    b = _ok("instagram", "instagram_apify", 1_200_000, likes=6_000)

    merged = median_consensus("instagram", [a, b])

    assert merged.status == "ok"
    assert merged.followers == 1_100_000
    assert merged.likes_1h == 5_500
    assert merged.source == "consensus_median"
    assert merged.raw["consensus"] is True
    assert len(merged.raw["providers"]) == 2


def test_median_consensus_single_provider_passes_through():
    a = _ok("x", "x_apify", 800_000)

    merged = median_consensus("x", [a])

    assert merged.source == "x_apify"
    assert merged.followers == 800_000
    assert merged.raw["consensus"] is False


def test_median_consensus_no_ok_returns_missing():
    bad = SocialSnapshot(platform="tiktok", status="fetch_error", timestamp_utc=datetime.now(timezone.utc), error="boom")

    merged = median_consensus("tiktok", [bad])

    assert merged.status == "all_sources_failed"
    assert merged.raw["consensus"] is False


def test_budget_caps_paid_provider(flask_client, monkeypatch):
    from heatwave.db import session_scope
    from heatwave.social_budget import consume, has_budget

    monkeypatch.setenv("BUDGET_DAILY_INSTAGRAM_APIFY", "2")

    with session_scope() as s:
        assert has_budget(s, "RAIN", "instagram", "instagram_apify") is True
        consume(s, "RAIN", "instagram", "instagram_apify")
        consume(s, "RAIN", "instagram", "instagram_apify")
        assert has_budget(s, "RAIN", "instagram", "instagram_apify") is False
