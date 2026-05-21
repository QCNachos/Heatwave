from __future__ import annotations

import subprocess

import typer
from sqlalchemy import func, select

from heatwave.models import BotEquitySnapshot, BotIdentity, BotTrade

from .config import DEFAULT_BOT_NAMES, get_config
from .orchestrator import build_runtimes, run_once, start
from .persistence import ensure_bot, session_scope
from .wallet import airdrop_sol, ensure_keypair, pubkey_for

app = typer.Typer(no_args_is_help=True)


@app.command("bootstrap-local")
def bootstrap_local() -> None:
    """Best-effort local bootstrap helper. Full chain init lives in scripts/bootstrap_local.sh."""
    cfg = get_config()
    cfg.bot_keypair_dir.mkdir(parents=True, exist_ok=True)
    for strategy, name in DEFAULT_BOT_NAMES.items():
        ensure_keypair(name)
        ensure_bot(name, strategy)
        typer.echo(f"{name}: {pubkey_for(name)}")
    typer.echo("Bot DB rows + keypairs ready. Run bottraders/scripts/bootstrap_local.sh for validator/program init.")


@app.command("run")
def run(strategy: str | None = typer.Option(None, "--strategy", "-s")) -> None:
    start(strategy)


@app.command("tick")
def tick(strategy: str | None = typer.Option(None, "--strategy", "-s")) -> None:
    for runtime in build_runtimes(strategy):
        typer.echo(f"{runtime.strategy_name}: {run_once(runtime)}")


@app.command("status")
def status() -> None:
    with session_scope() as session:
        bots = list(session.scalars(select(BotIdentity).order_by(BotIdentity.strategy.asc())))
        for bot in bots:
            trades = session.scalar(select(func.count(BotTrade.id)).where(BotTrade.bot_id == bot.id)) or 0
            latest = session.scalars(
                select(BotEquitySnapshot).where(BotEquitySnapshot.bot_id == bot.id).order_by(BotEquitySnapshot.captured_at.desc()).limit(1)
            ).first()
            equity = (latest.usdc_balance + latest.open_position_value_usd) if latest else 0.0
            typer.echo(f"{bot.name:20s} {bot.strategy:14s} trades={trades:<4} equity={equity:.2f} pubkey={bot.pubkey}")


@app.command("airdrop")
def airdrop(bot: str, sol: float = 1.0) -> None:
    typer.echo(airdrop_sol(bot, sol))


@app.command("mint-usdc")
def mint_usdc(bot: str, amount: float) -> None:
    """Placeholder for SPL mint command; bootstrap script owns actual mint authority."""
    typer.echo(f"mint-usdc requested bot={bot} amount={amount}. Use scripts/bootstrap_local.sh after local validator starts.")


@app.command("backtest")
def backtest(csv: str) -> None:
    typer.echo(f"Backtest not implemented yet; input={csv}")


@app.command("validator")
def validator() -> None:
    subprocess.run(["solana-test-validator", "--reset"], check=False)


if __name__ == "__main__":
    app()
