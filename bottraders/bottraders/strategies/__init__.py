from .funding_arb import FundingArbStrategy
from .liquidator import LiquidatorStrategy
from .market_maker import MarketMakerStrategy
from .mean_revert import MeanRevertStrategy
from .momentum import MomentumStrategy
from .noise_taker import NoiseTakerStrategy
from .oracle_arb import OracleArbStrategy

STRATEGY_CLASSES = {
    "oracle_arb": OracleArbStrategy,
    "funding_arb": FundingArbStrategy,
    "momentum": MomentumStrategy,
    "mean_revert": MeanRevertStrategy,
    "market_maker": MarketMakerStrategy,
    "liquidator": LiquidatorStrategy,
    "noise_taker": NoiseTakerStrategy,
}

__all__ = ["STRATEGY_CLASSES"]
