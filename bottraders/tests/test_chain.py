from bottraders.chain import PerpClient, derive_placeholder_position, symbol_hash


def test_symbol_hash_is_stable():
    assert symbol_hash("RAIN") == symbol_hash("rain")
    assert len(symbol_hash("RAIN")) == 32


def test_placeholder_position_is_deterministic():
    assert derive_placeholder_position("bot", 1) == derive_placeholder_position("bot", 1)


def test_dry_run_open_returns_tx(monkeypatch, tmp_path):
    monkeypatch.setenv("BOT_DRY_RUN", "true")
    monkeypatch.setenv("BOT_KEYPAIR_DIR", str(tmp_path))
    client = PerpClient("TestBot")
    result = client.open_position("long", 5.0, 10_000, 100.0)
    assert result.dry_run is True
    assert result.tx_signature.startswith("dryrun-open-")
    assert result.position_pda


def test_real_mode_without_onchain_client_returns_error(monkeypatch, tmp_path):
    import bottraders.chain as chain

    monkeypatch.setenv("BOT_DRY_RUN", "false")
    monkeypatch.setenv("HEATWAVE_PROGRAM_ID", "Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS")
    monkeypatch.setenv("BOT_KEYPAIR_DIR", str(tmp_path))
    monkeypatch.setattr(chain, "_try_import_onchain", lambda: (None, None))

    result = PerpClient("TestBot").open_position("long", 5.0, 10_000, 100.0)

    assert result.dry_run is False
    assert result.tx_signature == ""
    assert result.error_message == "onchain client unavailable"
