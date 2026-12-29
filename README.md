# Heatwave

[V4 paper market](http://localhost:3000/trade) lets you open a long or short, move the market price and replay a breakout. See the [index, vault checks and results](apps/beta/V4.md).

[V3 research](http://localhost:3000/research) compares position sizes, momentum bonuses and matched YouTube/Twitch coverage for 26 creators. See the [results and pilot checks](apps/beta/RESEARCH.md).

[Momentum V2](http://localhost:3000/momentum) adds an hourly index calculator, platform contributions and a paper long/short replay. Read the [methodology and historical checks](apps/beta/MOMENTUM.md).

The [Creator Index](http://localhost:3000/creator-index) compares current Twitch viewers with the same live broadcast roughly 15 minutes earlier. **End ÷ start × 100**. A rise from 10,000 to 12,000 gives 120. Open a live row to audit the arithmetic. The [video panel](http://localhost:3000/social?platform=youtube) displays YouTube counters separately.

The private calculator takes the equal-weight average of the selected platform scores. It accepts manually entered numbers for Twitch, YouTube, Instagram, TikTok and Facebook. Neither an example nor missing data can set a public reading. [Measurement notes](SOCIAL_DATA.md) cover permissions and limitations. No login, API keys, wallet or payments are needed for the social pilot.

The original article practice ledger, replay and watchlist remain separate from the social index. The [Solana and CSV development lab](LAB.md) also runs separately.

## Run the keyless pilot

Use this on a fresh private installation where YouTube syndication is permitted. The pilot starts Twitch audience tracking and hourly YouTube checks, and omits the Wikipedia worker, community search, Mastodon and the continuous Bluesky connection. No social API keys are required. A separate Compose project isolates its database. Stop the full beta first if it already owns port 3000.

```sh
docker compose -p heatwave-pilot -f docker-compose.yml -f compose.pilot.yaml up -d --build
```

Start with the [index and calculator](http://localhost:3000/creator-index). Open [social feeds](http://localhost:3000/social) and choose YouTube, or open [Twitch](http://localhost:3000/streams) and choose 15m change. Check [coverage](http://localhost:3000/credits#coverage). A first reading establishes a baseline. Twitch movement normally needs four consecutive observations and YouTube history needs two hourly checks. No demo readings fill gaps.

```sh
docker compose -p heatwave-pilot -f docker-compose.yml -f compose.pilot.yaml down
```

## Run the full beta

From the repository root with a current Docker Compose v2 installation, run

```sh
docker compose up -d --build
docker compose logs -f worker social-worker sky-worker stream-worker
```

Open [Heatwave](http://localhost:3000). The first refresh starts automatically. The worker logs how many of the 20 markets passed. Until then, the bundled historical sample is labeled stale, replay works and opening trades is disabled. Only the web service is published, on loopback by default. Stop with `docker compose down`. Do not add `-v` unless the waitlist and saved observations can be discarded.

The Bluesky worker consumes a continuous public stream. Check host bandwidth before starting on a metered connection. [Lower-traffic startup and YouTube options](SOCIAL_DATA.md#operator-setup) are available.

The old stack now starts separately with `docker compose -f compose.lab.yaml up --build`. The lab still uses port 3000. Keep it private and stop it before starting the beta on the same port.

## What a visitor can do

- Search 45 channels on the [Twitch board](http://localhost:3000/streams), inspect follower counts and make higher or lower calls when both services agree. Keep the stream worker running and return within 24 hours for the result.
- Open TikTok profiles on demand, inspect YouTube uploads where enabled and compare two authorized TikTok, Facebook or Instagram HTML snapshots locally. X analytics CSV files also stay in the browser. Community feeds and historical ranking studies are secondary panels. See [profile measurements](SOCIAL_DATA.md#major-platforms).
- In the full beta, browse [article markets](http://localhost:3000/markets), search by creator or symbol, compare daily moves and save a watchlist in the browser.
- Inspect 7, 30 or up to 90 days of views, navigate a chart with the arrow keys and inspect its underlying Wikimedia response.
- Open and close 1× long or short positions using 10,000 virtual credits. The [portfolio](http://localhost:3000/portfolio) reconstructs balances and net results from browser-local fills. Each side costs 0.025% of the stake, rounded to the nearest 0.01 with a 0.01 minimum. A position cannot pay out less than zero.
- Try [five historical calls](http://localhost:3000/replay) with the creator and following day's movement hidden. Flat outcomes are excluded. Calls do not affect balances.
- Opt in to a future invitation. A successful submission stores the request. Sending an invitation is a separate operator action.

These positions and watchlists belong to a browser profile. Clearing browser storage loses them. Anyone can modify their own local data. Never use these balances for money, prizes or ranking people.

## Data contract and recovery

The [Wikimedia Analytics API](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html) supplies CC0 daily `en.wikipedia/all-access/user` pageviews. They count article reads, including repeats. They say nothing about sentiment or combined social reach. One provider can lag, change definitions or receive artificial traffic. This signal is suitable for practice and exploration only. It is isolated from settlement and never replaces the social oracle.

1. The worker checks the pinned English Wikipedia page IDs and titles in [attention.py](apps/api/heatwave/attention.py). Redirects or renamed pages fail until reviewed. Corinna Kopf was excluded because the title redirected to another person.
2. [The collector](apps/api/heatwave/attention_refresh.py) reads articles sequentially every six hours, validates scope, dates, continuity and counts, then saves one last-known-good series per creator. It respects provider backoff, bounds timeouts and rejects regressed or truncated windows.
3. A failed check, data more than two UTC days behind, or no successful refresh for 12 hours makes a series stale. New entries stop. A stale close needs explicit consent and a positive count at least as recent as the entry. If the quote is unavailable, closing also stops.
4. The public server exposes only `GET /api/attention`, `GET /api/social` and `POST /api/waitlist` through Next. Browser reads never call Wikimedia directly. The feed refreshes when a tab returns to view and every three minutes while visible. Older charts retain their observation dates.

Check process health and data readiness independently. Readiness returns HTTP 503 if any market is stale. A temporary upstream outage should not restart the API.

```sh
docker compose ps
docker compose exec api python -c "import requests; print(requests.get('http://localhost:8000/ready', timeout=5).json())"
docker compose logs --tail=100 worker
```

If freshness drops, check `staleReason`, `asOf`, `checkedAt` and `updatedAt` on each [market record](http://localhost:3000/api/attention). Investigate provider access, worker health and changed titles. Do not relabel old observations as current. The archived file is a dated cold-start sample and never enables new trades.

## Deployment and invitations

Use one host, one API worker, one instance of each collector and a persistent local volume for SQLite. The web image uses Node 24 and the API image uses Python 3.12. Route a TLS reverse proxy to `127.0.0.1:3000`. Configure `PORT` and `BIND_ADDRESS` only when needed. Set `TRUST_EDGE_PROXY=true` only if the web port accepts connections exclusively from a trusted proxy that overwrites or appends the actual peer address at the right end of `X-Forwarded-For`. Otherwise leave it false. Keep port 8000 private. Only the web proxy supplies the API's trusted address.

Use a separate database and domain for staging. Monitor `/health` internally and the number of fresh markets from `/ready`. Back up the database using SQLite's online backup mechanism, encrypt private backups and test recovery. Do not expose the database or exports in a static directory. With multiple hosts, migrate storage and coordinate rate limits and refresh ownership first.

The beta stores normalized email, UTC consent time and consent version. Submissions are deduplicated. Ten attempts per address of origin per ten minutes and thirty attempts per second overall are permitted per API process. There is no public list or email sender. For an authorized operator to export to a new private file or delete one entry, use

```sh
docker compose exec api flask --app beta waitlist export /app/var/invites.jsonl
docker compose exec api flask --app beta waitlist delete
```

Move exports to protected storage and remove temporary copies after use. Before inviting visitors, supply the operator’s privacy contact and retention policy, review photo and name usage for the intended launch market, and test the signup and removal process. [Image credits](apps/beta/lib/portraits.json) are rendered at `/credits`. A photo license does not confer creator endorsement.

## Local development and tests

Use Python 3.12 and Node 24. For native development the API and worker must use the same database. Start the API first. The following commands use a dedicated local SQLite file.

```sh
cd apps/api
python -m venv .venv
.venv/bin/pip install -r requirements-beta.txt pytest
.venv/bin/python -m pytest -q tests/test_attention.py tests/test_waitlist.py tests/test_public_beta.py tests/test_social.py tests/test_streams.py tests/test_discussion.py tests/test_sky_feed.py tests/test_tag_feed.py tests/test_video_feed.py tests/test_*_probe.py
mkdir -p var
export DATABASE_URL="sqlite:///$PWD/var/beta.db"
.venv/bin/gunicorn --bind 127.0.0.1:8000 --threads 4 'beta:create_app()' &
.venv/bin/python attention_worker.py --once
.venv/bin/python stream_worker.py --once
.venv/bin/python social_worker.py --once
.venv/bin/python sky_worker.py --seconds 60
```

The attention command fails if any market is stale. Omit `--once` and `--seconds 60` to run the workers continuously, in separate processes. From the repository root in another shell, run

```sh
cd apps/beta
npm ci
npm test
npm run build
npm start
```

To run all seven full-stack browser checks, target **only a disposable beta instance**. The second test submits an example.org address. Set `CHROMIUM_PATH` to use a specific browser binary.

```sh
python -m pip install playwright
python -m playwright install chromium
python apps/beta/tests/practice.py http://127.0.0.1:3000
python apps/beta/tests/discovery.py http://127.0.0.1:3000
python apps/beta/tests/social.py http://127.0.0.1:3000
python apps/beta/tests/streams.py http://127.0.0.1:3000
python apps/beta/tests/profiles.py http://127.0.0.1:3000
python apps/beta/tests/momentum.py http://127.0.0.1:3000
python apps/beta/tests/momentum_v2.py http://127.0.0.1:3000
python apps/beta/tests/research.py http://127.0.0.1:3000
python apps/beta/tests/trade.py http://127.0.0.1:3000
python apps/beta/tests/creator_index.py http://127.0.0.1:3000
# Separately, against the refreshed pilot configuration only
python apps/beta/tests/pilot.py http://127.0.0.1:3000
```

The full legacy API suite requires `apps/api/requirements.txt` and the included CSV. Run `python -m pytest -q` from `apps/api` with those dependencies installed.
