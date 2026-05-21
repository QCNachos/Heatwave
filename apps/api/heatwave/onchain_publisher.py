"""Heatwave single-publisher Solana oracle worker.

Builds + signs the Anchor `publish_oracle_price` instruction and submits it to
the configured cluster (devnet by default). Best-effort; never blocks API
responses.

Anchor instruction layout (manual encoding to avoid pulling the full anchorpy IDL):
- 8-byte discriminator = first 8 bytes of sha256("global:publish_oracle_price")
- Borsh-encoded args in declared order
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import struct
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heatwave.config import get_solana_publisher_config
from heatwave.models import SocialOracleSnapshot

log = logging.getLogger("heatwave.onchain_publisher")

_SYSTEM_PROGRAM_ID = "11111111111111111111111111111111"
_PUBLISH_IX_NAME = "global:publish_oracle_price"


def _ix_discriminator(name: str) -> bytes:
    return hashlib.sha256(name.encode()).digest()[:8]


def publisher_enabled() -> bool:
    cfg = get_solana_publisher_config()
    return bool(cfg["enabled"] and cfg["program_id"] and (cfg["publisher_keypair_path"] or cfg["publisher_secret_b58"]))


@dataclass
class PublishResult:
    status: str
    signature: str | None = None
    error: str | None = None
    slot: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "signature": self.signature, "error": self.error, "slot": self.slot}


def _load_keypair():
    from solders.keypair import Keypair  # type: ignore

    cfg = get_solana_publisher_config()
    secret_b58 = cfg.get("publisher_secret_b58")
    if secret_b58:
        import base58

        decoded = base58.b58decode(secret_b58)
        return Keypair.from_bytes(decoded)
    path = cfg.get("publisher_keypair_path")
    if not path:
        raise RuntimeError("No Solana publisher keypair configured")
    raw = json.loads(Path(os.path.expanduser(path)).read_text())
    return Keypair.from_bytes(bytes(raw))


def _symbol_hash(symbol: str) -> bytes:
    return hashlib.sha256(symbol.upper().encode()).digest()


def _market_pda(program_id, symbol: str):
    from solders.pubkey import Pubkey  # type: ignore

    seeds = [b"market", _symbol_hash(symbol)]
    return Pubkey.find_program_address(seeds, program_id)


def _oracle_pda(program_id, market_pubkey):
    from solders.pubkey import Pubkey  # type: ignore

    seeds = [b"oracle", bytes(market_pubkey)]
    return Pubkey.find_program_address(seeds, program_id)


def _to_micro_usd(value: float) -> int:
    return max(0, int(round(float(value) * 1_000_000)))


def _to_bps(value: float, max_value: float = 100.0) -> int:
    capped = max(0.0, min(float(value), max_value))
    return int(round((capped / max_value) * 10_000))


def _encode_publish_args(snapshot: SocialOracleSnapshot, platforms_live: int) -> bytes:
    fair = _to_micro_usd(snapshot.fair_price_usd)
    mark = _to_micro_usd(snapshot.mark_price_usd)
    confidence_bps = _to_bps(snapshot.confidence * 100.0)
    level_bps = _to_bps(snapshot.level_score)
    momentum_bps = _to_bps(snapshot.momentum_score)
    normalized_bps = _to_bps(snapshot.normalized_popularity_score)
    followers_total = max(0, int(round(snapshot.followers_total)))
    engagement_1h = max(0, int(round(snapshot.engagement_1h)))
    platforms_live = max(0, min(int(platforms_live), 16))
    ts = snapshot.timestamp_utc
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    unix_ts = int(ts.timestamp())
    payload = b""
    payload += struct.pack("<Q", fair)
    payload += struct.pack("<Q", mark)
    payload += struct.pack("<H", confidence_bps)
    payload += struct.pack("<H", level_bps)
    payload += struct.pack("<H", momentum_bps)
    payload += struct.pack("<H", normalized_bps)
    payload += struct.pack("<Q", followers_total)
    payload += struct.pack("<Q", engagement_1h)
    payload += struct.pack("<B", platforms_live)
    payload += struct.pack("<q", unix_ts)
    return payload


def _platforms_live_from_snapshot(snapshot: SocialOracleSnapshot) -> int:
    statuses = [
        snapshot.instagram_status,
        snapshot.x_status,
        snapshot.tiktok_status,
        snapshot.youtube_status,
    ]
    return sum(1 for s in statuses if s == "ok")


def publish_snapshot(snapshot: SocialOracleSnapshot) -> dict[str, Any]:
    """Sign + submit `publish_oracle_price` ix. Returns PublishResult dict."""
    if not publisher_enabled():
        return PublishResult(status="disabled").to_dict()
    try:
        from solana.rpc.api import Client
        from solana.rpc.commitment import Confirmed
        from solders.instruction import AccountMeta, Instruction
        from solders.message import MessageV0
        from solders.pubkey import Pubkey
        from solders.transaction import VersionedTransaction
    except Exception as exc:
        log.warning("Solana SDK not installed: %s", exc)
        return PublishResult(status="sdk_missing", error=str(exc)).to_dict()

    cfg = get_solana_publisher_config()
    program_id = Pubkey.from_string(cfg["program_id"])
    rpc_url = cfg["rpc_url"] or "https://api.devnet.solana.com"

    try:
        keypair = _load_keypair()
    except Exception as exc:
        log.warning("Cannot load publisher keypair: %s", exc)
        return PublishResult(status="keypair_error", error=str(exc)).to_dict()

    market_pubkey, _market_bump = _market_pda(program_id, snapshot.market_symbol)
    oracle_pubkey, _oracle_bump = _oracle_pda(program_id, market_pubkey)

    discriminator = _ix_discriminator(_PUBLISH_IX_NAME)
    args = _encode_publish_args(snapshot, _platforms_live_from_snapshot(snapshot))
    data = discriminator + args

    accounts = [
        AccountMeta(pubkey=keypair.pubkey(), is_signer=True, is_writable=False),
        AccountMeta(pubkey=oracle_pubkey, is_signer=False, is_writable=True),
        AccountMeta(pubkey=market_pubkey, is_signer=False, is_writable=False),
        AccountMeta(pubkey=market_pubkey, is_signer=False, is_writable=False),
    ]
    ix = Instruction(program_id=program_id, accounts=accounts, data=data)

    client = Client(rpc_url)
    try:
        recent_blockhash = client.get_latest_blockhash(commitment=Confirmed).value.blockhash
        message = MessageV0.try_compile(
            payer=keypair.pubkey(),
            instructions=[ix],
            address_lookup_table_accounts=[],
            recent_blockhash=recent_blockhash,
        )
        tx = VersionedTransaction(message, [keypair])
        send_resp = client.send_transaction(tx)
        sig = str(send_resp.value)
    except Exception as exc:
        log.warning("Oracle publish failed for %s: %s", snapshot.market_symbol, exc)
        return PublishResult(status="rpc_error", error=str(exc)).to_dict()

    log.info("Published %s oracle price tx=%s", snapshot.market_symbol, sig)
    return PublishResult(status="submitted", signature=sig).to_dict()


def fetch_onchain_oracle(symbol: str) -> dict[str, Any] | None:
    """Read current OraclePrice PDA from chain. Used by frontend reader path."""
    try:
        from solana.rpc.api import Client
        from solders.pubkey import Pubkey
    except Exception:
        return None
    cfg = get_solana_publisher_config()
    if not cfg["program_id"]:
        return None
    program_id = Pubkey.from_string(cfg["program_id"])
    market_pubkey, _ = _market_pda(program_id, symbol)
    oracle_pubkey, _ = _oracle_pda(program_id, market_pubkey)
    client = Client(cfg["rpc_url"] or "https://api.devnet.solana.com")
    info = client.get_account_info(oracle_pubkey).value
    if info is None:
        return None
    raw = bytes(info.data)[8:]
    return _decode_oracle_account(raw, str(market_pubkey), str(oracle_pubkey))


def _decode_oracle_account(raw: bytes, market: str, address: str) -> dict[str, Any]:
    cursor = 0

    def take(n: int) -> bytes:
        nonlocal cursor
        b = raw[cursor : cursor + n]
        cursor += n
        return b

    market_bytes = take(32)  # noqa: F841
    publisher_bytes = take(32)
    fair = struct.unpack("<Q", take(8))[0]
    mark = struct.unpack("<Q", take(8))[0]
    confidence_bps = struct.unpack("<H", take(2))[0]
    level_bps = struct.unpack("<H", take(2))[0]
    momentum_bps = struct.unpack("<H", take(2))[0]
    normalized_bps = struct.unpack("<H", take(2))[0]
    followers_total = struct.unpack("<Q", take(8))[0]
    engagement_1h = struct.unpack("<Q", take(8))[0]
    platforms_live = struct.unpack("<B", take(1))[0]
    published_slot = struct.unpack("<Q", take(8))[0]
    published_unix_ts = struct.unpack("<q", take(8))[0]
    bump = struct.unpack("<B", take(1))[0]  # noqa: F841

    import base58

    return {
        "address": address,
        "market": market,
        "publisher": base58.b58encode(publisher_bytes).decode(),
        "fairPriceUsd": fair / 1_000_000.0,
        "markPriceUsd": mark / 1_000_000.0,
        "confidence": confidence_bps / 10_000.0,
        "levelScore": level_bps / 100.0,
        "momentumScore": momentum_bps / 100.0,
        "normalizedPopularityScore": normalized_bps / 100.0,
        "followersTotal": followers_total,
        "engagement1h": engagement_1h,
        "platformsLive": platforms_live,
        "publishedSlot": published_slot,
        "publishedUnixTs": published_unix_ts,
        "publishedAtUtc": datetime.fromtimestamp(published_unix_ts, tz=timezone.utc).isoformat()
        if published_unix_ts
        else None,
    }
