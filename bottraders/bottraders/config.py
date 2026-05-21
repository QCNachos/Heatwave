from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_BOT_NAMES = {
    "oracle_arb": "OracleArbBot01",
    "funding_arb": "FundingArbBot01",
    "momentum": "MomentumBot01",
    "mean_revert": "MeanRevertBot01",
    "market_maker": "MarketMakerBot01",
    "liquidator": "LiquidatorBot01",
    "noise_taker": "NoiseTakerBot01",
}


@dataclass(frozen=True)
class BotConfig:
    database_url: str
    api_url: str
    solana_rpc_url: str
    program_id: str | None
    market_symbol: str
    collateral_mint: str
    bot_keypair_dir: Path
    dry_run: bool
    default_margin_usdc: float
    max_margin_usdc: float


def get_config() -> BotConfig:
    repo_root = Path(__file__).resolve().parents[2]
    default_db = repo_root / "apps" / "api" / "var" / "heatwave.db"
    return BotConfig(
        database_url=os.environ.get("DATABASE_URL", f"sqlite:///{default_db}"),
        api_url=os.environ.get("HEATWAVE_API_URL", "http://localhost:8000"),
        solana_rpc_url=os.environ.get("SOLANA_RPC_URL", "http://127.0.0.1:8899"),
        program_id=os.environ.get("HEATWAVE_PROGRAM_ID"),
        market_symbol=os.environ.get("BOT_MARKET_SYMBOL", "RAIN").upper(),
        collateral_mint=os.environ.get("BOT_COLLATERAL_MINT", "Gh9ZwEmdLJ8DscKNTkTqPbNwLNNBjuSzaG9Vp2KGtKJr"),
        bot_keypair_dir=Path(os.environ.get("BOT_KEYPAIR_DIR", str(repo_root / "bottraders" / ".keys"))),
        dry_run=os.environ.get("BOT_DRY_RUN", "true").strip().lower() in {"1", "true", "yes", "on"},
        default_margin_usdc=float(os.environ.get("BOT_DEFAULT_MARGIN_USDC", "25")),
        max_margin_usdc=float(os.environ.get("BOT_MAX_MARGIN_USDC", "250")),
    )


def cadence_seconds(strategy: str, default: int) -> int:
    key = f"STRATEGY_CADENCE_{strategy.upper()}"
    try:
        return int(os.environ.get(key, str(default)))
    except ValueError:
        return default
