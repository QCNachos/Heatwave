def test_devnet_allows_fake_trading(flask_client, monkeypatch):
    monkeypatch.setenv("MODE", "devnet")
    res = flask_client.post(
        "/api/trade/preview",
        json={"marketSymbol": "CLAV", "side": "long", "marginUsd": 100, "leverage": 2},
    )
    assert res.status_code == 200


def test_devnet_allows_simulator(flask_client, monkeypatch):
    monkeypatch.setenv("MODE", "devnet")
    res = flask_client.post("/api/sim/advance", json={"steps": 1})
    assert res.status_code == 200
