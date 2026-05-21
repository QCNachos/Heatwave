"""Privy access-token verification and Flask request helpers."""

from __future__ import annotations

import os
from functools import wraps
from typing import Any, Callable

import requests
from flask import g, jsonify, request

PRIVY_API_BASE = "https://api.privy.io/v1"


def get_privy_config() -> dict[str, str | None]:
    return {
        "app_id": os.environ.get("PRIVY_APP_ID"),
        "app_secret": os.environ.get("PRIVY_APP_SECRET"),
    }


def privy_configured() -> bool:
    cfg = get_privy_config()
    return bool(cfg["app_id"] and cfg["app_secret"])


def _bearer_token() -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return None


def verify_access_token(token: str) -> dict[str, Any] | None:
    """Validate Privy user access token; returns user payload or None."""
    cfg = get_privy_config()
    app_id, secret = cfg["app_id"], cfg["app_secret"]
    if not app_id or not secret:
        return None
    try:
        resp = requests.get(
            f"{PRIVY_API_BASE}/users/me",
            headers={
                "Authorization": f"Bearer {token}",
                "privy-app-id": app_id,
            },
            auth=(app_id, secret),
            timeout=15,
        )
    except requests.RequestException:
        return None
    if resp.status_code != 200:
        return None
    return resp.json()


def resolve_privy_user_id(payload: dict[str, Any]) -> str:
    return str(payload.get("id") or payload.get("user_id") or payload.get("sub") or "")


def require_privy_auth(f: Callable) -> Callable:
    """Require valid Privy JWT when PRIVY_APP_ID is set; no-op when unset (local demo)."""

    @wraps(f)
    def decorated(*args, **kwargs):
        if not privy_configured():
            g.privy_user_id = None
            g.privy_payload = None
            return f(*args, **kwargs)
        token = _bearer_token()
        if not token:
            return jsonify({"error": "missing_authorization"}), 401
        payload = verify_access_token(token)
        if not payload:
            return jsonify({"error": "invalid_token"}), 401
        g.privy_payload = payload
        g.privy_user_id = resolve_privy_user_id(payload)
        return f(*args, **kwargs)

    return decorated
