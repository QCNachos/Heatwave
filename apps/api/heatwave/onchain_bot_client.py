"""Anchor client helpers for bot + init scripts (RAIN perp on devnet)."""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from heatwave.config import get_solana_publisher_config
from heatwave.onchain_perp import onchain_market_addresses

REPO_ROOT = Path(__file__).resolve().parents[3]
IDL_PATH = REPO_ROOT / "solana" / "target" / "idl" / "heatwave.json"
WEB_IDL_PATH = REPO_ROOT / "apps" / "web" / "lib" / "idl" / "heatwave.json"


def _idl_path() -> Path:
    if IDL_PATH.exists():
        return IDL_PATH
    return WEB_IDL_PATH


def load_keypair(path: Path):
    from solders.keypair import Keypair  # type: ignore

    raw = json.loads(path.read_text())
    return Keypair.from_bytes(bytes(raw))


async def _open_position_async(
    keypair_path: Path,
    symbol: str,
    side: str,
    margin_usdc: float,
    leverage_bps: int,
) -> tuple[str, str]:
    from anchorpy import Idl, Program, Provider, Wallet
    from anchorpy.provider import ConfirmOptions
    from solana.rpc.async_api import AsyncClient
    from solders.pubkey import Pubkey
    from solders.system_program import ID as SYSTEM_PROGRAM_ID
    from spl.token.instructions import get_associated_token_address
    from spl.token.constants import TOKEN_PROGRAM_ID

    cfg = get_solana_publisher_config()
    if not cfg["program_id"]:
        raise RuntimeError("HEATWAVE_PROGRAM_ID not set")

    addresses = onchain_market_addresses(symbol)
    if not addresses:
        raise RuntimeError(f"onchain addresses unavailable for {symbol}")

    kp = load_keypair(keypair_path)
    wallet = Wallet(kp)
    client = AsyncClient(cfg["rpc_url"])
    provider = Provider(client, wallet, options=ConfirmOptions(finalized=True))
    idl = Idl.from_json(_idl_path().read_text())
    program = Program(idl, Pubkey.from_string(cfg["program_id"]), provider)

    owner = wallet.public_key
    perp = Pubkey.from_string(addresses["perpPda"])
    market = Pubkey.from_string(addresses["marketPda"])
    oracle = Pubkey.from_string(addresses["oraclePda"])
    mint = Pubkey.from_string(addresses["collateralMint"])
    collateral_vault = get_associated_token_address(mint, perp, True)
    owner_collateral = get_associated_token_address(mint, owner, False)

    nonce = int(time.time() * 1000) & ((1 << 63) - 1)
    nonce_buf = nonce.to_bytes(8, "little")
    position, _ = Pubkey.find_program_address(
        [b"position", bytes(perp), bytes(owner), nonce_buf],
        program.program_id,
    )

    margin_raw = int(margin_usdc * 1_000_000)
    side_arg = {"long": {}} if side.lower() == "long" else {"short": {}}

    try:
        sig = await program.rpc["open_position"](
            side_arg,
            margin_raw,
            leverage_bps,
            nonce,
            ctx={
                "accounts": {
                    "owner": owner,
                    "perp": perp,
                    "market_config": market,
                    "market": market,
                    "oracle": oracle,
                    "position": position,
                    "owner_collateral": owner_collateral,
                    "collateral_vault": collateral_vault,
                    "token_program": TOKEN_PROGRAM_ID,
                    "system_program": SYSTEM_PROGRAM_ID,
                }
            },
        )
        return str(sig), str(position)
    finally:
        await client.close()


async def _close_position_async(keypair_path: Path, symbol: str, position_pubkey: str) -> str:
    from anchorpy import Idl, Program, Provider, Wallet
    from anchorpy.provider import ConfirmOptions
    from solana.rpc.async_api import AsyncClient
    from solders.pubkey import Pubkey
    from spl.token.instructions import get_associated_token_address
    from spl.token.constants import TOKEN_PROGRAM_ID

    cfg = get_solana_publisher_config()
    if not cfg["program_id"]:
        raise RuntimeError("HEATWAVE_PROGRAM_ID not set")
    addresses = onchain_market_addresses(symbol)
    if not addresses:
        raise RuntimeError(f"onchain addresses unavailable for {symbol}")

    kp = load_keypair(keypair_path)
    wallet = Wallet(kp)
    client = AsyncClient(cfg["rpc_url"])
    provider = Provider(client, wallet, options=ConfirmOptions(finalized=True))
    idl = Idl.from_json(_idl_path().read_text())
    program = Program(idl, Pubkey.from_string(cfg["program_id"]), provider)

    owner = wallet.public_key
    perp = Pubkey.from_string(addresses["perpPda"])
    market = Pubkey.from_string(addresses["marketPda"])
    oracle = Pubkey.from_string(addresses["oraclePda"])
    mint = Pubkey.from_string(addresses["collateralMint"])
    collateral_vault = get_associated_token_address(mint, perp, True)
    owner_collateral = get_associated_token_address(mint, owner, False)
    position = Pubkey.from_string(position_pubkey)

    try:
        sig = await program.rpc["close_position"](
            ctx={
                "accounts": {
                    "owner": owner,
                    "perp": perp,
                    "market_config": market,
                    "market": market,
                    "oracle": oracle,
                    "position": position,
                    "owner_collateral": owner_collateral,
                    "collateral_vault": collateral_vault,
                    "token_program": TOKEN_PROGRAM_ID,
                }
            },
        )
        return str(sig)
    finally:
        await client.close()


def open_position_sync(
    keypair_path: Path, symbol: str, side: str, margin_usdc: float, leverage_bps: int
) -> tuple[str, str]:
    return asyncio.run(_open_position_async(keypair_path, symbol, side, margin_usdc, leverage_bps))


def close_position_sync(keypair_path: Path, symbol: str, position_pubkey: str) -> str:
    return asyncio.run(_close_position_async(keypair_path, symbol, position_pubkey))
