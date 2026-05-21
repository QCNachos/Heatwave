import pytest

from heatwave.oracle import (
    compute_fair_price,
    compute_normalized_popularity_score,
    get_oracle_snapshot_from_row,
    power_mean,
)
from heatwave.pricing import compute_oracle_basis, funding_rate_8h


def test_power_mean_rewards_dominant_platform():
    values = [90.0, 20.0, 20.0, 20.0]
    simple_average = sum(values) / len(values)

    assert power_mean(values, [1.0, 1.0, 1.0, 1.0], 1.8) > simple_average


def test_final_score_weighting():
    score = compute_normalized_popularity_score(60.0, 90.0)

    assert score == pytest.approx(70.0, abs=0.02)


def test_price_transform_is_more_than_linear():
    assert compute_fair_price(80.0) / compute_fair_price(40.0) > 2.0


def test_basis_percent_math():
    assert compute_oracle_basis(105.0, 100.0) == pytest.approx(0.05)


def test_positive_funding_when_mark_and_long_skew_high():
    funding = funding_rate_8h(105.0, 100.0, 7_000_000.0, 1_000_000.0, 10_000_000.0)

    assert funding > 0


def test_replay_mode_uses_csv_fair_price():
    snapshot = get_oracle_snapshot_from_row(
        "CLAV",
        {
            "timestamp_utc": "2026-03-31T14:00:00Z",
            "fair_price_usd": 189.38,
            "market_close_usd": 189.42,
            "level_score": 61.2,
            "momentum_score": 58.7,
            "normalized_popularity_score": 60.37,
            "anomaly_risk_score": 3.2,
        },
        mode="replay",
    )

    assert snapshot.oracle_price_usd == 189.38
    assert snapshot.mark_price_usd == 189.42
    assert snapshot.methodology_version == "v0.1-replay"
