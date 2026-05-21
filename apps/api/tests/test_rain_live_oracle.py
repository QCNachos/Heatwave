from datetime import datetime, timezone

from heatwave.rain_live_oracle import _score_snapshots
from heatwave.social_ingestion.base import SocialSnapshot


def test_instagram_only_live_oracle_has_partial_confidence():
    score = _score_snapshots(
        [
            SocialSnapshot(
                platform="instagram",
                status="ok",
                timestamp_utc=datetime.now(timezone.utc),
                followers=5_000_000,
                likes_1h=20_000,
                comments_1h=1_000,
            ),
            SocialSnapshot(platform="x", status="missing_credentials", timestamp_utc=datetime.now(timezone.utc)),
        ]
    )
    assert 0.39 < score["confidence"] < 0.41
    assert score["fair_price_usd"] > 0
    assert score["normalized_popularity_score"] > 0


def test_four_platform_consensus_lifts_confidence():
    now = datetime.now(timezone.utc)
    score = _score_snapshots(
        [
            SocialSnapshot(platform="instagram", status="ok", timestamp_utc=now, followers=5_000_000, likes_1h=20_000),
            SocialSnapshot(platform="x", status="ok", timestamp_utc=now, followers=1_000_000, likes_1h=10_000),
            SocialSnapshot(platform="tiktok", status="ok", timestamp_utc=now, followers=4_000_000, views_1h=2_000_000),
            SocialSnapshot(platform="youtube", status="ok", timestamp_utc=now, followers=800_000, views_1h=300_000),
        ]
    )
    assert score["confidence"] >= 0.99
    assert score["followers_total"] >= 10_700_000

