#!/usr/bin/env python3
"""Initialize RAIN market PDAs on devnet/local validator (requires deployed program).

Usage:
  export HEATWAVE_PROGRAM_ID=<program_id>
  export SOLANA_RPC_URL=https://api.devnet.solana.com
  export SOLANA_PUBLISHER_KEYPAIR=~/.config/solana/id.json
  python scripts/init_rain_devnet.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "apps" / "api"))

IDL = REPO / "solana" / "target" / "idl" / "heatwave.json"
if not IDL.exists():
    IDL = REPO / "apps" / "web" / "lib" / "idl" / "heatwave.json"


async def main() -> None:
    program_id = os.environ.get("HEATWAVE_PROGRAM_ID")
    rpc = os.environ.get("SOLANA_RPC_URL", "https://api.devnet.solana.com")
    kp_path = os.environ.expanduser(os.environ.get("SOLANA_PUBLISHER_KEYPAIR", "~/.config/solana/id.json"))
    if not program_id:
        raise SystemExit("Set HEATWAVE_PROGRAM_ID")

    from anchorpy import Idl, Program, Provider, Wallet
    from anchorpy.provider import ConfirmOptions
    from solana.rpc.async_api import AsyncClient
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey
    from solders.system_program import ID as SYSTEM_PROGRAM_ID

    kp = Keypair.from_bytes(bytes(json.loads(Path(kp_path).read_text())))
    wallet = Wallet(kp)
    client = AsyncClient(rpc)
    provider = Provider(client, wallet, options=ConfirmOptions(finalized=True))
    idl = Idl.from_json(IDL.read_text())
    program = Program(idl, Pubkey.from_string(program_id), provider)

    sym_hash = hashlib.sha256(b"RAIN").digest()
    market, _ = Pubkey.find_program_address([b"market", sym_hash], program.program_id)
    vault, _ = Pubkey.find_program_address([b"vault", bytes(market)], program.program_id)
    oracle, _ = Pubkey.find_program_address([b"oracle", bytes(market)], program.program_id)
    perp, _ = Pubkey.find_program_address([b"perp", bytes(market)], program.program_id)

    try:
        print("Initializing market…", market)
        await program.rpc["initialize_market"](
            list(sym_hash),
            ctx={"accounts": {"authority": wallet.public_key, "market_config": market, "system_program": SYSTEM_PROGRAM_ID}},
        )

        print("Initializing vault…", vault)
        await program.rpc["initialize_vault"](
            ctx={"accounts": {"market_config": market, "vault": vault, "system_program": SYSTEM_PROGRAM_ID}}
        )

        print("Initializing oracle… publisher", wallet.public_key)
        await program.rpc["initialize_oracle"](
            wallet.public_key,
            ctx={"accounts": {"authority": wallet.public_key, "market_config": market, "oracle": oracle, "system_program": SYSTEM_PROGRAM_ID}},
        )

        print("Initializing perp…", perp)
        await program.rpc["initialize_perp"](
            50_000,
            10_000_000_000_000,
            ctx={"accounts": {"authority": wallet.public_key, "market_config": market, "perp": perp, "system_program": SYSTEM_PROGRAM_ID}},
        )
    finally:
        await client.close()
    print("Done. Set ONCHAIN_PUBLISHER_ENABLED=true and copy IDL to apps/web if needed.")


if __name__ == "__main__":
    asyncio.run(main())
