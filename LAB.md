# Heatwave Creator Markets (local MVP)

Oracle-anchored **vault** perpetual demo: no order book. CSV-driven **CLAV** market, RAIN social oracle path, and static cards for other creators.

## Prerequisites

- Docker with Compose v2
- CSV at `data/clavicular_hourly_social_oracle_data_with_ohlcv_2025-04-01_to_2026-03-31.csv` (included in repo)

## Run

From repository root:

```bash
docker compose -f compose.lab.yaml up --build
```

- Web: [http://localhost:3000](http://localhost:3000) (redirects to `/markets`)
- API: [http://localhost:8000/health](http://localhost:8000/health)

## Demo flow

1. Open **Markets**, click **Clavicular (CLAV)**.
2. Confirm candle chart, **Oracle** vs **Mark**, vault stats, no bid/ask ladder.
3. Enter margin (e.g. `1000`), leverage `5x`, **Open long** (or short).
4. Use **+1h** / **+1d** in the top bar to advance simulation; PnL and marks refresh from the next CSV row.
5. **Portfolio** lists open positions; **Close** returns margin + PnL (minus fees).

Theme toggle (moon/sun) persists in the browser (`next-themes`).

## Sophie Rain (live social oracle + CSV fallback)

RAIN now has a live social-oracle adapter path plus a demo CSV fallback. Free/scalable path:

- **Instagram**: official Instagram Graph Business Discovery when these env vars exist:
  - `INSTAGRAM_GRAPH_ACCESS_TOKEN`
  - `INSTAGRAM_BUSINESS_ACCOUNT_ID`
  - `RAIN_INSTAGRAM_USERNAME` (default `sophieraiin`)
- **X**: adapter activates only when `X_BEARER_TOKEN` exists. Without a token, UI shows `missing credentials` instead of pretending X is live.

Refresh live oracle:

```bash
curl -X POST http://localhost:8000/api/oracle/RAIN/refresh
curl http://localhost:8000/api/oracle/RAIN/status
```

RAIN oracle prints every 15 minutes. In `MODE=demo`, Heatwave can generate 1-minute market candles between oracle prints; the oracle line is forward-filled until the next print. In `MODE=production`, candles must come from real fills only.

CSV fallback uses the **same column contract** as the Clavicular CSV (`fair_price_usd`, OHLCV, scores), and is demo-only. Drop a file at:

- Default path: `data/sophie_rain_hourly_social_oracle_data_with_ohlcv.csv`, **or**
- Override: `export RAIN_SOCIAL_ORACLE_CSV=/absolute/path/to.csv`

Until a live snapshot or CSV exists, `/markets/RAIN` responds with source-status cards and setup hints. CSV snapshot pricing uses the **latest CSV row** (not the CLAV simulation clock).

## Four-platform social oracle

Heatwave ingests four creator platforms (Instagram, X, TikTok, YouTube). Each platform has multiple providers tried in chain; when ≥ 2 providers return `ok` we take the **median** across them and trust the agreement (consensus mode).

Provider chain per platform:

- **Instagram** → `instagram_public_html` (direct) → `instagram_proxy` (ScrapingBee / ScraperAPI fallback) → `instagram_apify`
- **X** → `x_apify` → `x_nitter_pool` (only if `X_NITTER_ENABLED=true`)
- **TikTok** → `tiktok_public_html` (parses SIGI_STATE) → `tiktok_apify`
- **YouTube** → `youtube_data_api_v3` (Google official, free 10k units/day)

Env vars to enable each provider:

```bash
APIFY_TOKEN=...                    # IG/X/TikTok via Apify actors
YOUTUBE_API_KEY=...                # YouTube Data API v3
SCRAPINGBEE_API_KEY=...            # IG fallback proxy
SCRAPERAPI_API_KEY=...             # IG fallback proxy
INSTAGRAM_GRAPH_ACCESS_TOKEN=...   # IG Graph (last resort, business discovery)
X_BEARER_TOKEN=...                 # X official API basic tier
X_NITTER_ENABLED=false             # Nitter is off by default in 2026
NITTER_INSTANCES=https://nitter.net,https://nitter.poast.org
SCRAPER_TIMEOUT_SECONDS=12
ROLLING_POSTS_LOOKBACK=12

# Per-(platform, provider) per-day request cap. 0 = unlimited.
BUDGET_DAILY_DEFAULT=0
BUDGET_DAILY_INSTAGRAM_APIFY=200
BUDGET_DAILY_TIKTOK_APIFY=200
```

Signal model:

- Followers drive `level_score` (4-platform power-mean).
- Rolling 1h/24h deltas of likes, comments, views, retweets drive `momentum_score`.
- Multi-provider median per platform + spread-aware confidence (`SOURCE_WEIGHTS = {ig: 0.40, x: 0.20, tiktok: 0.25, youtube: 0.15}`).
- No Google Trends or GDELT.

## Single-publisher Solana on-chain oracle

Every successful 15-min refresh signs + posts an Anchor `publish_oracle_price` ix to Solana, populating an `OraclePrice` PDA at seeds `[b"oracle", market_config]`. See [solana/README.md](solana/README.md) for program layout, deploy steps, and the publisher env vars (`ONCHAIN_PUBLISHER_ENABLED`, `HEATWAVE_PROGRAM_ID`, `SOLANA_PUBLISHER_KEYPAIR`, `SOLANA_RPC_URL`).

The frontend reads this directly via `GET /api/oracle/<symbol>/onchain` and renders the devnet explorer link inside the platform breakdown card.

## RAIN: real on-chain synthetic perp

`RAIN` is the first market with on-chain settlement. The Anchor program also exposes a USDC-collateralized perp market:

- `initialize_perp(max_leverage_bps, max_open_interest)` — market authority bootstraps the `PerpMarket` PDA.
- `open_position(side, margin, leverage_bps, nonce)` — wallet-signed; transfers USDC into the vault, opens a `PositionState` PDA, reads entry price from `OraclePrice`.
- `close_position()` — settles PnL vs current `OraclePrice.mark_price_micro_usd` and returns collateral ± PnL.
- `liquidate_position()` — anyone may call when the loss-to-margin ratio breaches 90%.

Trading panel automatically swaps to `OnchainTradePanel` for RAIN, using `@coral-xyz/anchor` + Privy embedded Solana wallets to build, sign, and send the tx straight from the user's in-app wallet — no backend signer in the trade path.

CLAV remains an off-chain CSV-replay paper market for demo/playback purposes. Other creators are oracle-only (no trading) until promoted to on-chain.

Useful endpoints:

```bash
curl -X POST http://localhost:8000/api/oracle/RAIN/refresh
curl http://localhost:8000/api/oracle/RAIN/status
curl -X POST http://localhost:8000/api/oracle/refresh-all
curl http://localhost:8000/api/oracle/ALIX/status
```

## Runtime modes

```bash
# Local demo
MODE=demo
ORACLE_MODE=replay

# Production shape
MODE=production
ORACLE_MODE=recompute
```

- `MODE=demo`: CSV replay, simulation clock, synthetic 1-minute candles, fake tape rows, and local vault fills are allowed.
- `MODE=production`: no CSV replay for live market state, no fake order flow, no generated candles. If real maker/bot/trader fills are absent, markets show paused/no-liquidity states.
- `ORACLE_MODE=replay`: use precomputed CSV `fair_price_usd`, level, momentum, and normalized score.
- `ORACLE_MODE=recompute`: calculate oracle output from raw social metrics via the formula helpers.

Useful oracle endpoints:

```bash
curl http://localhost:8000/api/markets/CLAV/oracle/latest
curl http://localhost:8000/api/oracle/methodology
curl "http://localhost:8000/api/markets/RAIN/candles?interval=1m"
```

## Kai Cenat (Pyth test harness)

**KAI** uses **Pyth Hermes SOL/USD** + **CoinGecko** SOL history for candles (scaled demo index). This is **not** the Heatwave social oracle — it validates settlement/reference plumbing separately from RAIN.

## Paper / local only

No blockchain, no real funds. SQLite + seeded demo wallet balance **4382.61 USDC**.

## Development without Docker

**API** (from `apps/api`):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///$(pwd)/var/heatwave.db
export CSV_PATH="$(pwd)/../../data/clavicular_hourly_social_oracle_data_with_ohlcv_2025-04-01_to_2026-03-31.csv"
mkdir -p var && flask --app app run --port 8000
```

**Web** (from `apps/web`):

```bash
npm install
export NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

## On-chain program (Rust / Anchor)

The **Solana** stub (market + vault PDAs, no perp math yet) lives under [`solana/`](solana/). See [`solana/README.md`](solana/README.md) for Anchor install, `anchor build`, and devnet deploy.

## Tests

```bash
cd apps/api && source .venv/bin/activate && PYTHONPATH=. pytest tests/
```
