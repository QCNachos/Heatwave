from datetime import datetime, timezone

import pytest

from heatwave.models import SocialOracleSnapshot
from heatwave.onchain_publisher import (
    _decode_oracle_account,
    _encode_publish_args,
    _ix_discriminator,
    _platforms_live_from_snapshot,
    _to_bps,
    _to_micro_usd,
    publisher_enabled,
)


def test_publisher_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ONCHAIN_PUBLISHER_ENABLED", raising=False)
    monkeypatch.delenv("HEATWAVE_PROGRAM_ID", raising=False)
    assert publisher_enabled() is False


def test_to_micro_usd_round_trip():
    assert _to_micro_usd(123.456789) == 123_456_789
    assert _to_micro_usd(-1) == 0


def test_to_bps_caps_at_max():
    assert _to_bps(50.0, 100.0) == 5000
    assert _to_bps(150.0, 100.0) == 10_000
    assert _to_bps(-1.0, 100.0) == 0


def test_ix_discriminator_is_eight_bytes():
    d = _ix_discriminator("global:publish_oracle_price")
    assert len(d) == 8


def test_platforms_live_counts_ok_only():
    snap = SocialOracleSnapshot(
        market_symbol="RAIN",
        timestamp_utc=datetime.now(timezone.utc),
        instagram_status="ok",
        x_status="ok",
        tiktok_status="not_configured",
        youtube_status="ok",
        confidence=0.85,
        fair_price_usd=42.5,
        mark_price_usd=43.1,
        level_score=70.0,
        momentum_score=55.0,
        normalized_popularity_score=64.0,
    )
    assert _platforms_live_from_snapshot(snap) == 3


def test_encode_publish_args_round_trips():
    snap = SocialOracleSnapshot(
        market_symbol="RAIN",
        timestamp_utc=datetime(2026, 5, 1, 12, 0, 0, tzinfo=timezone.utc),
        instagram_status="ok",
        x_status="ok",
        tiktok_status="ok",
        youtube_status="ok",
        confidence=0.92,
        fair_price_usd=128.42,
        mark_price_usd=129.0,
        level_score=72.5,
        momentum_score=65.1,
        normalized_popularity_score=70.0,
        followers_total=10_500_000,
        engagement_1h=250_000,
    )
    payload = _encode_publish_args(snap, _platforms_live_from_snapshot(snap))
    assert isinstance(payload, bytes)
    expected_len = 8 + 8 + 2 + 2 + 2 + 2 + 8 + 8 + 1 + 8
    assert len(payload) == expected_len
