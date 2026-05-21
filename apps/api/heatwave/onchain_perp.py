"""Onchain perp market routing.

Exposes program id, derived PDA addresses, and devnet USDC mint to the frontend
so it can construct + sign the open/close/liquidate instructions directly via
@coral-xyz/anchor without needing a backend signer.
"""

from __future__ import annotations

import hashlib
from typing import Any

from heatwave.config import get_solana_publisher_config
from heatwave.creator_registry import get_creator

DEVNET_USDC_MINT = "Gh9ZwEmdLJ8DscKNTkTqPbNwLNNBjuSzaG9Vp2KGtKJr"


def _to_b58(raw: bytes) -> str:
    import base58

    return base58.b58encode(raw).decode()


def _symbol_hash(symbol: str) -> bytes:
    return hashlib.sha256(symbol.upper().encode()).digest()


def _pda(program_id_bytes: bytes, seeds: list[bytes]) -> str:
    try:
        from solders.pubkey import Pubkey  # type: ignore
    except Exception:
        return ""
    program_id = Pubkey.from_bytes(program_id_bytes)
    addr, _bump = Pubkey.find_program_address(seeds, program_id)
    return str(addr)


def onchain_market_addresses(symbol: str) -> dict[str, Any] | None:
    cfg = get_solana_publisher_config()
    if not cfg["program_id"]:
        return None
    try:
        import base58
    except Exception:
        return None
    try:
        program_bytes = base58.b58decode(cfg["program_id"])
    except Exception:
        return None
    creator = get_creator(symbol)
    if creator is None:
        return None
    sym_hash = _symbol_hash(symbol)
    market_addr = _pda(program_bytes, [b"market", sym_hash])
    if not market_addr:
        return None
    market_bytes = base58.b58decode(market_addr)
    return {
        "symbol": symbol.upper(),
        "programId": cfg["program_id"],
        "cluster": cfg["cluster"],
        "rpcUrl": cfg["rpc_url"],
        "collateralMint": DEVNET_USDC_MINT,
        "symbolHash": sym_hash.hex(),
        "marketPda": market_addr,
        "vaultPda": _pda(program_bytes, [b"vault", market_bytes]),
        "oraclePda": _pda(program_bytes, [b"oracle", market_bytes]),
        "perpPda": _pda(program_bytes, [b"perp", market_bytes]),
    }


def onchain_position_pda(symbol: str, owner_b58: str, nonce: int) -> str | None:
    cfg = get_solana_publisher_config()
    if not cfg["program_id"]:
        return None
    try:
        import base58
    except Exception:
        return None
    try:
        program_bytes = base58.b58decode(cfg["program_id"])
        owner_bytes = base58.b58decode(owner_b58)
    except Exception:
        return None
    sym_hash = _symbol_hash(symbol)
    market_addr = _pda(program_bytes, [b"market", sym_hash])
    if not market_addr:
        return None
    market_bytes = base58.b58decode(market_addr)
    perp_addr = _pda(program_bytes, [b"perp", market_bytes])
    if not perp_addr:
        return None
    perp_bytes = base58.b58decode(perp_addr)
    nonce_bytes = int(nonce).to_bytes(8, "little", signed=False)
    return _pda(program_bytes, [b"position", perp_bytes, owner_bytes, nonce_bytes])


def is_onchain_perp_symbol(symbol: str) -> bool:
    """V1 only RAIN is on-chain. Other creators stay paper / discovery only."""
    return symbol.upper() == "RAIN"
