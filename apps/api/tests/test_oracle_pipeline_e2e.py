from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from heatwave.rain_live_oracle import _score_snapshots, process_publish_retries, refresh_social_oracle
from heatwave.social_ingestion.base import SocialSnapshot


def _four_platform_snapshots() -> list[SocialSnapshot]:
    now = datetime.now(timezone.utc)
    return [
        SocialSnapshot(
            platform="instagram",
            status="ok",
            timestamp_utc=now,
            followers=5_000_000,
            likes_1h=20_000,
            comments_1h=1_000,
            source="instagram_public_html",
            source_confidence=0.8,
        ),
        SocialSnapshot(
            platform="x",
            status="ok",
            timestamp_utc=now,
            followers=1_000_000,
            likes_1h=10_000,
            comments_1h=500,
            mentions_1h=200,
            source="x_apify",
            source_confidence=0.7,
        ),
        SocialSnapshot(
            platform="tiktok",
            status="ok",
            timestamp_utc=now,
            followers=4_000_000,
            views_1h=2_000_000,
            likes_1h=50_000,
            source="tiktok_public_html",
            source_confidence=0.75,
        ),
        SocialSnapshot(
            platform="youtube",
            status="ok",
            timestamp_utc=now,
            followers=800_000,
            views_1h=300_000,
            likes_1h=5_000,
            source="youtube_data_api_v3",
            source_confidence=0.9,
        ),
    ]


def test_score_snapshots_matches_expected_formula():
    score = _score_snapshots(_four_platform_snapshots())
    assert score["confidence"] >= 0.75
    assert score["fair_price_usd"] == pytest.approx(
        428.75 * (0.55 + score["normalized_popularity_score"] / 100.0) * max(score["confidence"], 0.35),
        rel=1e-6,
    )
    assert score["mark_price_usd"] > 0
    assert score["followers_total"] >= 10_700_000


@patch("heatwave.rain_live_oracle.refresh_creator_sources")
@patch("heatwave.rain_live_oracle._maybe_publish_onchain")
def test_refresh_social_oracle_persists_snapshot_and_returns_public(mock_publish, mock_sources, flask_client):
    from heatwave.db import session_scope
    from heatwave.models import SocialOracleSnapshot

    mock_sources.return_value = _four_platform_snapshots()
    mock_publish.return_value = {"status": "submitted", "signature": "testsig123"}

    with session_scope() as session:
        payload = refresh_social_oracle(session, "RAIN")

    assert payload["symbol"] == "RAIN"
    assert payload["confidence"] >= 0.75
    assert payload["fairPriceUsd"] > 0
    assert "instagram" in payload["sources"]
    mock_publish.assert_called_once()

    from sqlalchemy import select

    with session_scope() as session:
        row = session.scalars(
            select(SocialOracleSnapshot)
            .where(SocialOracleSnapshot.market_symbol == "RAIN")
            .order_by(SocialOracleSnapshot.timestamp_utc.desc())
            .limit(1)
        ).first()
        assert row is not None
        fair = row.fair_price_usd
    assert fair == payload["fairPriceUsd"]


@patch("heatwave.rain_live_oracle.refresh_creator_sources")
def test_refresh_social_oracle_cached_skips_ingestion(mock_sources, flask_client):
    from heatwave.db import session_scope
    from heatwave.models import SocialOracleSnapshot
    from heatwave.rain_live_oracle import _bucket_15m, refresh_social_oracle

    now = datetime.now(timezone.utc)
    bucket = _bucket_15m(now)
    with session_scope() as session:
        session.add(
            SocialOracleSnapshot(
                market_symbol="RAIN",
                timestamp_utc=bucket,
                instagram_status="ok",
                x_status="ok",
                tiktok_status="ok",
                youtube_status="ok",
                confidence=0.9,
                fair_price_usd=400.0,
                mark_price_usd=401.0,
                level_score=50.0,
                momentum_score=60.0,
                normalized_popularity_score=55.0,
            )
        )
        session.flush()
        payload = refresh_social_oracle(session, "RAIN")

    assert payload["cached"] is True
    mock_sources.assert_not_called()


@patch("heatwave.onchain_publisher.publish_snapshot")
def test_process_publish_retries_succeeds(mock_publish, flask_client):
    from heatwave.db import session_scope
    from heatwave.models import SocialOracleSnapshot

    now = datetime.now(timezone.utc)
    with session_scope() as session:
        row = SocialOracleSnapshot(
            market_symbol="RAIN",
            timestamp_utc=now,
            instagram_status="ok",
            x_status="ok",
            tiktok_status="ok",
            youtube_status="ok",
            confidence=0.99,
            fair_price_usd=400.0,
            mark_price_usd=401.0,
            level_score=50.0,
            momentum_score=60.0,
            normalized_popularity_score=55.0,
            tx_status="retry_pending",
            tx_retry_count=1,
            tx_next_retry_at=now,
        )
        session.add(row)
        session.flush()
        row_id = row.id

    mock_publish.return_value = {"status": "submitted", "signature": "retry_sig"}

    with patch("heatwave.onchain_publisher.publisher_enabled", return_value=True):
        with session_scope() as session:
            stats = process_publish_retries(session)

    assert stats["attempted"] >= 1
    assert stats["succeeded"] >= 1

    with session_scope() as session:
        updated = session.get(SocialOracleSnapshot, row_id)
        assert updated is not None
        assert updated.tx_status == "submitted"
        assert updated.tx_signature == "retry_sig"


@patch("heatwave.onchain_publisher.publish_snapshot")
def test_publish_payload_encoding(mock_publish, flask_client):
    from heatwave.models import SocialOracleSnapshot
    from heatwave.onchain_publisher import _encode_publish_args

    snap = SocialOracleSnapshot(
        market_symbol="RAIN",
        timestamp_utc=datetime(2026, 5, 18, 12, 0, tzinfo=timezone.utc),
        instagram_status="ok",
        x_status="ok",
        tiktok_status="not_configured",
        youtube_status="not_configured",
        confidence=0.8,
        fair_price_usd=428.75,
        mark_price_usd=429.0,
        level_score=72.5,
        momentum_score=88.0,
        normalized_popularity_score=65.0,
        followers_total=6_000_000,
        engagement_1h=120_000,
    )
    raw = _encode_publish_args(snap, platforms_live=2)
    assert len(raw) > 0
    mock_publish.return_value = {"status": "disabled"}
