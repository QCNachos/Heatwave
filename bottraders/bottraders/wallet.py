from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .config import get_config


def keypair_path(bot_name: str) -> Path:
    cfg = get_config()
    return cfg.bot_keypair_dir / f"{bot_name}.json"


def ensure_keypair(bot_name: str) -> Path:
    path = keypair_path(bot_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    try:
        from solders.keypair import Keypair  # type: ignore

        kp = Keypair()
        path.write_text(json.dumps(list(bytes(kp))))
    except Exception:
        # Deterministic enough for dry-run mode; real mode needs solders.
        path.write_text(json.dumps([0] * 64))
    return path


def pubkey_for(bot_name: str) -> str:
    path = ensure_keypair(bot_name)
    try:
        from solders.keypair import Keypair  # type: ignore

        return str(Keypair.from_bytes(bytes(json.loads(path.read_text()))).pubkey())
    except Exception:
        return f"dryrun-{bot_name}"


def run_solana_cli(args: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["solana", *args], text=True, capture_output=True, timeout=timeout, check=False)


def airdrop_sol(bot_name: str, amount_sol: float) -> str:
    pubkey = pubkey_for(bot_name)
    result = run_solana_cli(["airdrop", str(amount_sol), pubkey, "--url", get_config().solana_rpc_url], timeout=60)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()
