#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

export SOLANA_RPC_URL="${SOLANA_RPC_URL:-http://127.0.0.1:8899}"
export BOT_DRY_RUN="${BOT_DRY_RUN:-true}"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/apps/api/var/heatwave.db}"

echo "Heatwave local bootstrap"
echo "RPC: $SOLANA_RPC_URL"
echo "DB:  $DATABASE_URL"

if ! pgrep -f "solana-test-validator" >/dev/null 2>&1; then
  echo "Starting solana-test-validator in background..."
  solana-test-validator --reset --quiet > "$ROOT/bottraders/validator.log" 2>&1 &
  sleep 5
else
  echo "solana-test-validator already running"
fi

echo "Building Solana program..."
(cd solana && cargo-build-sbf --manifest-path programs/heatwave/Cargo.toml)

echo "Creating bot keypairs + DB rows..."
PYTHONPATH="$ROOT/apps/api:$ROOT/bottraders" python -m bottraders.cli bootstrap-local

echo "Airdropping SOL to bot wallets (best effort)..."
for bot in OracleArbBot01 FundingArbBot01 MomentumBot01 MeanRevertBot01 MarketMakerBot01 LiquidatorBot01 NoiseTakerBot01; do
  PYTHONPATH="$ROOT/apps/api:$ROOT/bottraders" python -m bottraders.cli airdrop "$bot" 1 || true
done

cat <<EOF

Bootstrap complete.

Next:
  1. Deploy/init the Anchor program if HEATWAVE_PROGRAM_ID is not set yet.
  2. Start API:        cd apps/api && flask --app app run --port 8000
  3. Start oracle:     cd apps/api && python oracle_worker.py
  4. Start bots:       PYTHONPATH=apps/api:bottraders python -m bottraders.cli run

BOT_DRY_RUN=true keeps trades persisted even before the on-chain PDAs are initialized.
EOF
