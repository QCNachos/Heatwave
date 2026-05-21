from heatwave.pricing import execution_price, funding_rate_8h


def test_execution_long_more_expensive_when_long_skewed():
    mark = 100.0
    oracle = 100.0
    notional = 1_000_000.0
    avail = 7_280_000.0
    max_oi = 25_000_000.0
    long_heavy = execution_price(
        mark, oracle, "long", notional, avail, 20_000_000.0, 2_000_000.0, max_oi
    )
    short_heavy = execution_price(
        mark, oracle, "long", notional, avail, 2_000_000.0, 20_000_000.0, max_oi
    )
    assert long_heavy > short_heavy


def test_funding_clamped():
    fr = funding_rate_8h(200.0, 100.0, 0.0, 0.0, 25_000_000.0)
    assert fr == 0.015
    fr2 = funding_rate_8h(1.0, 100.0, 0.0, 0.0, 25_000_000.0)
    assert fr2 == -0.015
