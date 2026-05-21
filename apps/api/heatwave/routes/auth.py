from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from heatwave.db import session_scope
from heatwave.models import User, Wallet
from heatwave.privy_auth import require_privy_auth, resolve_privy_user_id

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _decode_base58(value: str) -> bytes:
    n = 0
    for ch in value:
        idx = _B58_ALPHABET.find(ch)
        if idx < 0:
            raise ValueError("invalid base58")
        n = n * 58 + idx
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    leading_zeros = len(value) - len(value.lstrip("1"))
    return (b"\0" * leading_zeros) + raw


def _valid_solana_address(value: str) -> bool:
    try:
        return len(_decode_base58(value)) == 32
    except ValueError:
        return False


@bp.post("/session")
@require_privy_auth
def sync_session():
    """Upsert user row from Privy login + embedded Solana wallet address."""
    body = request.get_json(silent=True) or {}
    wallet_address = (body.get("walletAddress") or "").strip()
    privy_id = getattr(g, "privy_user_id", None) or ""
    payload = getattr(g, "privy_payload", None) or {}

    if not privy_id and payload:
        privy_id = resolve_privy_user_id(payload)
    if not privy_id:
        return jsonify({"error": "privy_user_missing"}), 400
    if wallet_address and not _valid_solana_address(wallet_address):
        return jsonify({"error": "invalid_wallet_address"}), 400

    email = None
    linked = payload.get("linked_accounts") or payload.get("linkedAccounts") or []
    for acct in linked:
        if isinstance(acct, dict) and acct.get("type") == "email":
            email = acct.get("address")
            break

    display = email or f"Trader {privy_id[:8]}"

    with session_scope() as session:
        user = session.scalars(select(User).where(User.privy_user_id == privy_id)).first()
        if user is None:
            user = session.scalars(select(User).where(User.external_id == privy_id)).first()
        if user is None:
            user = User(external_id=privy_id, display_name=display, privy_user_id=privy_id)
            session.add(user)
            session.flush()
            session.add(Wallet(user_id=user.id, balance_usd=0.0))
        else:
            user.privy_user_id = privy_id
            user.display_name = display
        if wallet_address:
            user.wallet_pubkey = wallet_address
        user.last_seen_at = datetime.now(timezone.utc)
        session.flush()
        return jsonify(
            {
                "userId": user.id,
                "privyUserId": user.privy_user_id,
                "walletPubkey": user.wallet_pubkey,
                "displayName": user.display_name,
            }
        )
