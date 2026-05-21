from bottraders.market_state import OpenPosition
from bottraders.strategies.base import MarketState
from bottraders.strategies.funding_arb import FundingArbStrategy
from bottraders.strategies.liquidator import LiquidatorStrategy
from bottraders.strategies.mean_revert import MeanRevertStrategy
from bottraders.strategies.momentum import MomentumStrategy
from bottraders.strategies.oracle_arb import OracleArbStrategy


def state(**overrides):
    base = dict(
        symbol="RAIN",
        mark_price_usd=101.0,
        oracle_price_usd=100.0,
        funding_rate_8h=0.0,
        long_oi=0.0,
        short_oi=0.0,
        recent_marks=[(i, 100.0 + i * 0.1) for i in range(60)],
        open_position=None,
        all_open_positions=[],
    )
    base.update(overrides)
    return MarketState(**base)


def test_oracle_arb_shorts_rich_mark():
    action = OracleArbStrategy().evaluate(state(mark_price_usd=101.0, oracle_price_usd=100.0))[0]
    assert action.kind == "open"
    assert action.side == "short"


def test_funding_arb_longs_negative_funding():
    action = FundingArbStrategy().evaluate(state(funding_rate_8h=-0.001))[0]
    assert action.kind == "open"
    assert action.side == "long"


def test_momentum_goes_long_on_uptrend():
    action = MomentumStrategy().evaluate(state())[0]
    assert action.kind == "open"
    assert action.side == "long"


def test_mean_revert_shorts_high_z():
    marks = [(i, 100.0) for i in range(30)]
    action = MeanRevertStrategy().evaluate(state(mark_price_usd=120.0, recent_marks=marks))[0]
    assert action.kind == "open"
    assert action.side == "short"


def test_liquidator_flags_underwater_position():
    pos = OpenPosition("pda1", "long", 100.0, 50_000, 100.0)
    action = LiquidatorStrategy().evaluate(state(mark_price_usd=80.0, all_open_positions=[pos]))[0]
    assert action.kind == "liquidate"
    assert action.target_position_pda == "pda1"
