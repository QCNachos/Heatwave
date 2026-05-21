from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path

from .config import get_config
from .wallet import ensure_keypair, keypair_path, pubkey_for


@dataclass(frozen=True)
class ChainResult:
    tx_signature: str
    position_pda: str
    price_usd: float
    dry_run: bool
    error_message: str | None = None


def symbol_hash(symbol: str) -> bytes:
    return hashlib.sha256(symbol.upper().encode()).digest()


def derive_placeholder_position(bot_pubkey: str, nonce: int) -> str:
    digest = hashlib.sha256(f"{bot_pubkey}:{nonce}".encode()).hexdigest()
    return digest[:44]


def _try_import_onchain():
    try:
        from heatwave.onchain_bot_client import close_position_sync, open_position_sync

        return open_position_sync, close_position_sync
    except Exception:
        return None, None


class PerpClient:
    """Solana perp client for bot strategies."""

    def __init__(self, bot_name: str):
        self.cfg = get_config()
        self.bot_name = bot_name
        ensure_keypair(bot_name)
        self.pubkey = pubkey_for(bot_name)
        self._kp_path = keypair_path(bot_name)

    def open_position(self, side: str, margin_usdc: float, leverage_bps: int, price_usd: float) -> ChainResult:
        nonce = uuid.uuid4().int & ((1 << 63) - 1)
        position_pda = derive_placeholder_position(self.pubkey, nonce)
        if self.cfg.dry_run or not self.cfg.program_id:
            return ChainResult(
                tx_signature=f"dryrun-open-{uuid.uuid4().hex}",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=True,
            )

        open_sync, close_sync = _try_import_onchain()
        if open_sync is None:
            return ChainResult(
                tx_signature="",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=False,
                error_message="onchain client unavailable",
            )

        try:
            sig, position = open_sync(
                Path(self._kp_path),
                self.cfg.market_symbol,
                side,
                margin_usdc,
                leverage_bps,
            )
            return ChainResult(tx_signature=sig, position_pda=position, price_usd=price_usd, dry_run=False)
        except Exception as exc:
            return ChainResult(
                tx_signature="",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=False,
                error_message=str(exc),
            )

    def close_position(self, position_pda: str, price_usd: float) -> ChainResult:
        if self.cfg.dry_run or not self.cfg.program_id:
            return ChainResult(
                tx_signature=f"dryrun-close-{uuid.uuid4().hex}",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=True,
            )

        _open_sync, close_sync = _try_import_onchain()
        if close_sync is None:
            return ChainResult(
                tx_signature="",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=False,
                error_message="onchain client unavailable",
            )

        try:
            sig = close_sync(Path(self._kp_path), self.cfg.market_symbol, position_pda)
            return ChainResult(tx_signature=sig, position_pda=position_pda, price_usd=price_usd, dry_run=False)
        except Exception as exc:
            return ChainResult(
                tx_signature="",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=False,
                error_message=str(exc),
            )

    def liquidate_position(self, position_pda: str, price_usd: float) -> ChainResult:
        if self.cfg.dry_run or not self.cfg.program_id:
            return ChainResult(
                tx_signature=f"dryrun-liquidate-{uuid.uuid4().hex}",
                position_pda=position_pda,
                price_usd=price_usd,
                dry_run=True,
            )
        return ChainResult(
            tx_signature="",
            position_pda=position_pda,
            price_usd=price_usd,
            dry_run=False,
            error_message="real on-chain liquidation is not implemented for bots yet",
        )
