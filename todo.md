# Heatwave devnet — manual checklist

Code for the [devnet release plan](.cursor/plans/devnet_release_readiness_0bd5ac36.plan.md) is in the repo. **You** still need to run the steps below (dashboards, keys, deploy, funding).

---

## 1. Privy (embedded wallet + API auth)

- [ ] Create app at [Privy Dashboard](https://dashboard.privy.io)
- [ ] Enable **Solana embedded wallets**
- [ ] Set **create on login** for Solana (`users-without-wallets` or `all-users`)
- [ ] Enable login methods you want (email, Google, X, Discord, etc.)
- [ ] Copy **App ID** → `NEXT_PUBLIC_PRIVY_APP_ID` (web) and `PRIVY_APP_ID` (API)
- [ ] Copy **App secret** → `PRIVY_APP_SECRET` (API only — never commit)
- [ ] In Privy dashboard, add allowed **origins** for local + production URLs (e.g. `http://localhost:3000`, your Vercel URL)

---

## 2. Local environment files

- [ ] Copy [`apps/web/.env.example`](apps/web/.env.example) → `apps/web/.env.local` (or root `.env` if you use that for Next)
- [ ] Copy [`apps/api/.env.example`](apps/api/.env.example) → `apps/api/.env` or project root `.env` (whatever you use for Flask)
- [ ] Fill all empty values (Privy, Solana, program id after deploy)

**Web (minimum):**

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_PRIVY_APP_ID=<from_privy>
NEXT_PUBLIC_SOLANA_RPC_URL=https://api.devnet.solana.com   # or http://localhost:8899 for docker validator
NEXT_PUBLIC_SOLANA_CLUSTER=devnet
```

**API (minimum after deploy):**

```bash
MODE=devnet
PRIVY_APP_ID=<same_as_web>
PRIVY_APP_SECRET=<from_privy>
SOLANA_RPC_URL=https://api.devnet.solana.com
SOLANA_CLUSTER=devnet
HEATWAVE_PROGRAM_ID=<after_anchor_deploy>
ONCHAIN_PUBLISHER_ENABLED=true
SOLANA_PUBLISHER_KEYPAIR=~/.config/solana/id.json
CORS_ORIGINS=http://localhost:3000
```

- [ ] First web install (if `npm install` fails on Privy peers):  
  `cd apps/web && npm install @solana-program/memo --legacy-peer-deps`

---

## 3. Solana CLI + devnet program deploy

Prereqs: [Solana CLI](https://solana.com/docs/intro/installation), [Anchor 0.32.1](solana/README.md), Rust 1.85.

- [ ] Point CLI at devnet and fund deploy wallet:

```bash
solana config set --url https://api.devnet.solana.com
solana config set --keypair ~/.config/solana/id.json
solana airdrop 2
```

- [ ] Build program:

```bash
cd solana
anchor build
```

- [ ] Sync program id (updates `declare_id!` + `Anchor.toml`):

```bash
anchor keys sync --provider.cluster devnet
```

- [ ] Deploy:

```bash
anchor deploy --provider.cluster devnet
```

- [ ] Note deployed **program id** → set `HEATWAVE_PROGRAM_ID` everywhere (API, docker, bots)
- [ ] Copy fresh IDL to frontend (if you changed program after last commit):

```bash
cp solana/target/idl/heatwave.json apps/web/lib/idl/heatwave.json
```

---

## 4. Initialize RAIN on-chain PDAs

Uses publisher keypair (market authority). Run **once per cluster/program deploy**.

- [ ] Set env then run init script:

```bash
export HEATWAVE_PROGRAM_ID=<deployed_id>
export SOLANA_RPC_URL=https://api.devnet.solana.com
export SOLANA_PUBLISHER_KEYPAIR=~/.config/solana/id.json
python scripts/init_rain_devnet.py
```

- [ ] Confirm oracle read works:

```bash
curl http://localhost:8000/api/oracle/RAIN/onchain
```

---

## 5. Oracle publisher + social keys (live RAIN oracle)

- [ ] Background worker runs automatically in docker (`oracle-worker` service) — refreshes all creators every 15m, RAIN every 1m, retries failed on-chain publishes every 1m
- [ ] Local worker without docker: `cd apps/api && python oracle_worker.py`

- [ ] `ONCHAIN_PUBLISHER_ENABLED=true` on API + `oracle-worker` (docker-compose or local worker)
- [ ] Run oracle worker if not using compose: `cd apps/api && python oracle_worker.py`
- [ ] For **live** social ingestion (not CSV-only), configure keys in API env — see root [README.md](README.md) (Instagram Graph, `X_BEARER_TOKEN`, `APIFY_TOKEN`, `YOUTUBE_API_KEY`, etc.)
- [ ] Oracle refresh from UI requires Privy login when `PRIVY_APP_ID` is set — sign in first, then refresh RAIN

---

## 6. Fund wallets (devnet)

**Your embedded wallet (traders):**

- [ ] Sign in via app → copy address from header menu
- [ ] [Solana faucet](https://faucet.solana.com/) → devnet SOL (tx fees)
- [ ] Devnet USDC for margin — mint `Gh9ZwEmdLJ8DscKNTkTqPbNwLNNBjuSzaG9Vp2KGtKJr` to your ATA (SPL CLI / devnet USDC faucet). UI hints: **Devnet funds** panel on RAIN market + Portfolio

**Publisher wallet:**

- [ ] Enough SOL on `SOLANA_PUBLISHER_KEYPAIR` for `publish_oracle_price` txs

**Bot wallets (optional real on-chain bots):**

- [ ] `bottraders/scripts/bootstrap_local.sh` or create keys under `bottraders/.keys/`
- [ ] Airdrop SOL to each bot pubkey
- [ ] Set `BOT_DRY_RUN=false` only after program + PDAs exist

---

## 7. Run stack locally

**Docker (validator + API + web aligned on `localhost:8899`):**

- [ ] Export in shell or `.env` at repo root:

```bash
export HEATWAVE_PROGRAM_ID=<deployed_id>
export NEXT_PUBLIC_PRIVY_APP_ID=<privy_app_id>
export PRIVY_APP_ID=<privy_app_id>
export PRIVY_APP_SECRET=<privy_secret>
export ONCHAIN_PUBLISHER_ENABLED=true
```

- [ ] `docker compose -f compose.lab.yaml up --build`
- [ ] Open http://localhost:3000 → Sign in → `/markets/RAIN` → open/close perp

**Without Docker:**

- [ ] API: `cd apps/api && flask --app app run --port 8000`
- [ ] Web: `cd apps/web && npm run dev`
- [ ] Same env vars as above; align `NEXT_PUBLIC_SOLANA_RPC_URL` with API `SOLANA_RPC_URL`

---

## 8. Smoke test (minimum viable devnet demo)

- [ ] Sign in (Privy) — embedded Solana wallet created
- [ ] Export private key once (account menu) — confirm modal works
- [ ] `GET /api/onchain/RAIN/addresses` returns PDAs (not 503)
- [ ] Open small RAIN long/short on devnet — tx on [Solana Explorer](https://explorer.solana.com/?cluster=devnet)
- [ ] Portfolio → **On-chain positions (RAIN)** lists position → **Close** works
- [ ] CLAV paper trade still works (`MODE=devnet`)

---

## 9. Hosted devnet (credible beta)

- [ ] Deploy **Flask API** (Fly / Railway / Render) with same env as API `.env.example`
- [ ] Deploy **Next.js** on Vercel with `NEXT_PUBLIC_API_URL` = hosted API HTTPS URL
- [ ] Set `CORS_ORIGINS` on API to your Vercel origin(s)
- [ ] Privy dashboard: add production web origin
- [ ] (Recommended) Move `DATABASE_URL` to **Postgres** (e.g. Supabase Postgres URL) — identity stays **Privy**, not Supabase Auth
- [ ] Use dedicated RPC (Helius / QuickNode devnet) if public devnet RPC rate-limits you

---

## 10. Production-shaped (later)

- [ ] `BOT_DRY_RUN=false` + funded bot keys → real bot tape on explorer
- [ ] Rotate `SOLANA_PUBLISHER_KEYPAIR` via on-chain `set_oracle_publisher` when needed
- [ ] Security review: who can call oracle refresh, publisher key storage, RLS if using Supabase
- [ ] Mainnet: new program deploy, mainnet USDC mint config (not hardcoded devnet mint)

---

## Quick reference

| Item | Where |
|------|--------|
| Init RAIN PDAs | `scripts/init_rain_devnet.py` |
| Web env template | `apps/web/.env.example` |
| API env template | `apps/api/.env.example` |
| Solana program docs | `solana/README.md` |
| Devnet USDC mint | `Gh9ZwEmdLJ8DscKNTkTqPbNwLNNBjuSzaG9Vp2KGtKJr` |
