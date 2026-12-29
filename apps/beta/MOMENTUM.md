# Heatwave Creator Index V2

Open [/momentum](http://localhost:3000/momentum). This lab has no execution or settlement connection. The live 15-minute Twitch ratio remains a separate product surface.

## A receipt any trader can check

Use four completed hours of activity A, B, C, D. For a video basket subtract successive totals from five readings of the same videos. For a live channel use the mean simultaneous audience during each hour, equivalent to viewer-hours for a one-hour window. A single snapshot cannot establish that mean.

1. Add B + C + D.
2. Add the positive parts of B − A, C − B and D − C. A slowdown already reduces the activity total. The bonus for a previous increase drops out after three hours.
3. Divide by 3,000 for points. Multiply each score by its weight and sum.

For a single platform with 10k, 20k, 30k and 40k views, (90k + 30k) / 3,000 gives 40. Four more hours of 45k give 46.67, 48.33, 46.67 and 45. An abrupt fall can move the index immediately. Alternating spikes can earn more bonus than steady traffic at the same average. This creates manipulation risk. Check repeated bursts, source delays and revisions before accepting a live quote.

| Trial basket | Activity in thousands | Base | Bonus | Weight | Points | Effective share |
|---|---|---:|---:|---:|---:|---:|
| YouTube | 10, 20, 30, 40 | 30 | 10 | 60% | 24 | 92.8% |
| Twitch | 5, 5, 5, 5 | 5 | 0 | 35% | 1.75 | 6.8% |
| Pornhub | 2, 2, 2, 2 | 2 | 0 | 5% | 0.1 | 0.4% |

Total 25.85. All three inputs are hypothetical. The two-source default is 60/40. The weights are editorial assumptions per unit. Audience size, overlapping viewers and viewing time make the true exposure different. Keep one fixed basket across a comparison group. No creator-level weight changes, implicit redistribution or sentiment adjustment. For a pilot, collect simultaneous histories for a matched cohort, publish median realized contributions and outage rates, then freeze the unit conversion and weights for a version. Compare against a held-out period before changing versions.

## Market and carry

Paper mark = index × (1 + pressure / 2,000). Pressure ranges from −100 to 100. The slider describes an assumed proportion of net demand, with linear interpolation over the trade. The 5% maximum premium is a scenario parameter. Changing demand cannot change the index.

Hourly funding = (mark / index − 1) / 8, bounded at ±0.5%. Multiply by the opening mark each hour for a one-unit payment. Above index, longs pay shorts. Below index, shorts pay longs. At zero index and mark no new ticket opens, existing tickets can close and carry is zero. Missing data breaks a run. Each side pays 2.5 basis points at entry and exit. Net long result = exit mark − entry mark − signed funding − fees. Reverse the price move and funding for shorts. Positions expire in one to six hours. No collateral model, short loss cap, spread, slippage, funding pool or liquidation engine is assumed. Production needs an executable price, robust time-averaged premium, payment counterparty, margin rules and an outage settlement policy.

## Reproduce the research

From apps/beta with Python 3.11+ and Node 24, download the pinned public research inputs into temporary storage. The preparation step checks SHA-256 digests. No credentials are required. Use the data only within applicable permissions.

```sh
d=$(mktemp -d)
curl -fL https://raw.githubusercontent.com/quanghieu2608/youtube-views-tracker/3007464f46b45aa78c5a3a105fd5dd9caca3e57a/state.json.gz -o "$d/views.gz"
curl -fL https://mcauleylab.ucsd.edu/public_datasets/gdrive/twitch/100k_a.csv -o "$d/chat.csv"
python3 scripts/prepare-momentum.py "$d/views.gz" "$d/chat.csv" > "$d/runs.json"
node scripts/replay-momentum.mjs "$d/runs.json" > "$d/report.json"
diff -u app/momentum/replay.json "$d/report.json"
npm test
```

- [YouTube tracker](https://github.com/quanghieu2608/youtube-views-tracker/tree/3007464f46b45aa78c5a3a105fd5dd9caca3e57a) by quanghieu2608. Use 48 hours ending 17:00 UTC on Dec 29, 2026. Select tracked videos present at the opening boundary for each channel, requiring all readings within three minutes of their UTC hours. Exclude new uploads. Individual revisions offset gains. A negative aggregate change or missing observation breaks the run. Third-party archive coverage and retention can bias the sample. This is separate from Heatwave's YouTube feed.
- [UC San Diego Twitch dataset](https://cseweb.ucsd.edu/~jmcauley/datasets.html#twitch), 100k subset. Count sampled chat session starts in six ten-minute bins per broadcast hour. Treat stop times as exclusive. Skip the first observed hour and require continuous sampled presence. Rejoins can count again. These arrivals test the mechanics on a second signal. They cannot validate viewer-hours or platform weights.
- The repository Clavicular CSV contributes 8,760 synthetic YouTube hours to a separate stress test. The interactive illustration is hand constructed. The two archive examples show the first 13-hour run in each input with positive activity throughout those hours.

Every eligible window opens both directions. The engine checks opposite price moves, opposite transfers and combined losses equal to fees. Repeat with flat premiums of 0%, +2% and −2%. Read the [full report](app/momentum/replay.json) for each scenario. These are overlapping windows with hindsight selection for data availability. No inference about expected returns or real market demand follows from them.

| Neutral mark | Hours | Pairs | Zero starts excluded | Long wins | Short wins | Follow last change, wins / signals |
|---|---:|---:|---:|---:|---:|---:|
| YouTube | 1 | 216 | 725 | 58 | 83 | 59 / 163 |
| YouTube | 6 | 140 | 622 | 41 | 84 | 50 / 105 |
| Twitch | 1 | 9,168 | 1,250 | 3,271 | 4,596 | 3,413 / 7,692 |
| Twitch | 6 | 304 | 26 | 127 | 158 | 118 / 261 |

Follow last change takes the sign of D − C and skips ties. Both sides can lose after fees. Quiet channels dominate the YouTube sample, so coverage and sample composition matter as much as the win counts. Confirm rights to use and distribute any source commercially before launching a live index.
