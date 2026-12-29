# Heatwave Bot Traders

Bottraders is a long-running Python service that keeps RAIN market activity alive locally. It runs seven strategy bots on intervals, records all trades/equity to the same `DATABASE_URL` as the Flask API, and can be swapped from dry-run to local-validator/devnet once Solana PDAs are initialized.

## Strategies

- `oracle_arb`: fades mark/oracle deviations over 50 bps.
- `funding_arb`: trades funding polarity.
- `momentum`: EMA-12/EMA-48 trend follower.
- `mean_revert`: z-score fade vs recent mark mean.
- `market_maker`: keeps inventory opposite current OI skew.
- `liquidator`: scans open bot positions for 90% margin loss.
- `noise_taker`: small random trades to keep the tape moving.

## Local Run

From repo root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r apps/api/requirements.txt
pip install -e bottraders

export PYTHONPATH="$(pwd)/apps/api:$(pwd)/bottraders"
export DATABASE_URL="sqlite:///$(pwd)/apps/api/var/heatwave.db"
export HEATWAVE_API_URL=http://localhost:8000
export BOT_DRY_RUN=true

bottraders bootstrap-local
bottraders tick --strategy noise_taker
bottraders run
```

Start API separately:

```bash
cd apps/api
flask --app app run --port 8000
```

Start oracle loop separately:

```bash
cd apps/api
python oracle_worker.py
```

Open:

- Markets: http://localhost:3000/markets/RAIN
- Bots: http://localhost:3000/bots

## Docker Compose

```bash
docker compose -f compose.lab.yaml up --build
```

Services:

- `validator`: local Solana validator
- `api`: Flask API
- `oracle-worker`: recurring social oracle refresh
- `bottraders`: APScheduler strategy runner
- `web`: Next.js app

Default `BOT_DRY_RUN=true` means bots persist visible trades before Anchor market setup exists. Set `BOT_DRY_RUN=false` after program deployment and PDA initialization.

## Swap To Devnet

```bash
export BOT_DRY_RUN=false
export SOLANA_RPC_URL=https://api.devnet.solana.com
export HEATWAVE_PROGRAM_ID=<program id>
export DATABASE_URL=sqlite:///$(pwd)/apps/api/var/heatwave.db
```

Then run:

```bash
bottraders run
```

## Swap To Supabase

Use Supabase Postgres URL as `DATABASE_URL` for both API and bottraders:

```bash
export DATABASE_URL=postgresql+psycopg://postgres:<password>@<host>:5432/postgres
```

No model change needed. Existing SQLAlchemy `create_all()` creates the bot tables.

## Important V1 Limits

- Dry-run mode persists trades but does not settle on-chain.
- Real Solana mode requires `initialize_market`, `initialize_oracle`, and `initialize_perp` to be run first.
- `mint-usdc` CLI is a placeholder until local mint authority bootstrap is finalized.
