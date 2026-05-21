from sqlalchemy import select

from heatwave.db import session_scope
from heatwave.models import User


def test_privy_session_rejects_invalid_wallet(flask_client, monkeypatch):
    monkeypatch.setenv("PRIVY_APP_ID", "app")
    monkeypatch.setenv("PRIVY_APP_SECRET", "secret")

    import heatwave.privy_auth as privy_auth

    monkeypatch.setattr(
        privy_auth,
        "verify_access_token",
        lambda _token: {"id": "privy-test", "linked_accounts": [{"type": "email", "address": "dev@example.com"}]},
    )

    res = flask_client.post(
        "/api/auth/session",
        json={"walletAddress": "not-a-solana-address"},
        headers={"Authorization": "Bearer ok"},
    )

    assert res.status_code == 400
    assert res.get_json()["error"] == "invalid_wallet_address"


def test_privy_session_upserts_user_wallet(flask_client, monkeypatch):
    monkeypatch.setenv("PRIVY_APP_ID", "app")
    monkeypatch.setenv("PRIVY_APP_SECRET", "secret")

    import heatwave.privy_auth as privy_auth

    monkeypatch.setattr(
        privy_auth,
        "verify_access_token",
        lambda _token: {"id": "privy-test", "linked_accounts": [{"type": "email", "address": "dev@example.com"}]},
    )
    wallet = "11111111111111111111111111111111"

    res = flask_client.post(
        "/api/auth/session",
        json={"walletAddress": wallet},
        headers={"Authorization": "Bearer ok"},
    )

    assert res.status_code == 200
    assert res.get_json()["walletPubkey"] == wallet

    with session_scope() as session:
        user = session.scalars(select(User).where(User.privy_user_id == "privy-test")).one()
        assert user.wallet_pubkey == wallet
