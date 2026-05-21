import time

import pytest

from heatwave.coingecko_client import _parse_market_chart_prices
from heatwave.pyth_client import _parse_price_feed


def test_coingecko_market_chart_parser_filters_bad_rows():
    prices = _parse_market_chart_prices(
        {
            "prices": [
                [1_700_000_000_000, "100.5"],
                ["bad", 101],
                [1_700_003_600_000, 102],
                [1_700_001_800_000, -1],
            ]
        }
    )

    assert prices == [(1_700_000_000, 100.5), (1_700_003_600, 102.0)]


def test_coingecko_market_chart_parser_requires_valid_prices():
    with pytest.raises(ValueError):
        _parse_market_chart_prices({"prices": []})


def test_pyth_price_feed_parser_reports_confidence_and_staleness(monkeypatch):
    now = int(time.time())
    monkeypatch.setenv("PYTH_MAX_PRICE_AGE_SEC", "60")

    payload = _parse_price_feed(
        {
            "price": {
                "price": "15000000000",
                "conf": "7500000",
                "expo": -8,
                "publish_time": now - 10,
            }
        }
    )

    assert payload["priceUsd"] == 150.0
    assert payload["confidenceUsd"] == 0.075
    assert payload["confidencePct"] == 0.05
    assert payload["ageSec"] <= 10
    assert payload["isStale"] is False


def test_pyth_price_feed_parser_marks_stale(monkeypatch):
    now = int(time.time())
    monkeypatch.setenv("PYTH_MAX_PRICE_AGE_SEC", "30")

    payload = _parse_price_feed(
        {
            "price": {
                "price": "15000000000",
                "conf": "7500000",
                "expo": -8,
                "publish_time": now - 120,
            }
        }
    )

    assert payload["isStale"] is True
