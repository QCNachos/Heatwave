# Creator Index V3 research

The [research page](http://localhost:3000/research) compares sizing, momentum formulas and same-creator data availability. V2 remains the default paper formula. No automatic price uses the paired feed.

## Short-side diagnostic

Use the [V2 data preparation steps](MOMENTUM.md) to create the temporary runs file, then run these commands in apps/beta.

```sh
node scripts/compare.mjs "$d/runs.json" > "$d/compare.json"
diff -u app/momentum/compare.json "$d/compare.json"
```

The [complete results](app/momentum/compare.json) express returns in basis points. Each side pays 2.5 basis points at entry and exit. There is no funding at a zero premium. These are simulated payouts under unlimited ability to meet losses, with no spread, market impact, collateral, forced exit or reinvestment. Interpret percentages as sensitivity to the tested path.

| Input | Hold | Pairs | Short wins | Short, one unit | Short, equal amount | Long, equal amount | Worst individual short |
|---|---:|---:|---:|---:|---:|---:|---:|
| Twitch | 1h | 9,168 | 4,596 | +3.63% | −0.81% | +0.71% | −986.01% |
| Twitch | 6h | 147 | 71 | −2.33% | −16.47% | +16.36% | −454.01% |
| YouTube | 1h | 216 | 83 | +2.37% | −10.16% | +10.05% | −800.25% |
| YouTube | 6h | 30 | 19 | +12.11% | −30.81% | +30.69% | −875.27% |

- With one unit per trade, divide the sum of net results by the sum of starting marks. Large starting marks get more weight. With a fixed amount per trade, take the arithmetic mean of each net result divided by its starting mark. Tiny denominators dominate some observations. The worst individual loss uses the starting mark as denominator.
- Start at the first computable index and advance by the holding period within each run. The holding periods do not overlap. Adjacent indices still share observations. Retain only positive starting activity, even if the exit is zero. The six-hour counts differ from V2 because V2 used every possible start.
- For one-hour Twitch windows, dropping the first and last index of each run leaves 2,296 pairs and lowers one-unit short results to +1.65%. Requiring at least ten mean arrivals per hour instead leaves 2,177 pairs and raises equal-amount shorts to +4.88%. Both choices change the sample. Neither identifies a causal threshold. YouTube has just 25 eligible runs in the baseline one-hour comparison, with a fixed set of tracked videos and no new uploads.
- The two archives reflect different populations and units. Twitch counts sampled chat arrivals. YouTube records video view changes. Clavicular remains a separate synthetic control. These historical tests cannot determine cross-platform weights, execution quality or expected profit.

## Which bonus?

Take the last three hours of activity. The base divides the sum by 3,000. V2 adds each positive hourly increase to that sum before division. The V3 trial adds only the positive difference between the latest and oldest of four hours. On 10k, 20k, 10k, 20k the trial scores 20 versus 23.33 for V2. Both formulas give 40 on 10k, 20k, 30k, 40k. The trial reduces repeated spike bonuses but increases one-hour Twitch short wins to 5,350 of 9,168. There is insufficient evidence to promote it.

## Paired coverage

The [private pilot](../../README.md#run-the-keyless-pilot) enables HEATWAVE_COHORT=on alongside Atom in the API and social worker. The standard installation keeps extended video collection off. The extra 22 pinned channel IDs have matching Twitch references on their YouTube pages. Four existing account pairs bring the total to 26. The page links to both profiles for review. This is preliminary identity evidence. No fuzzy matching or guessed Clavicular mapping is used.

On Dec 29, 2026 around 17:41 UTC, the local pilot collected a first YouTube snapshot for 26 of 26 pairs. Four had a live, corroborated Twitch sample (Papaplatte, TheGrefg, Gaules and Trymacs). The remaining 22 were offline. Zero four-hour windows were available. These counts describe one check. The full YouTube worker reported a source error for MrBeast outside this cohort. Repeating the collection requires running the pilot services.

GET /api/cohort reads the local database. Each channel needs five consecutive observations 60 ± 3 minutes apart, the same video IDs and publication dates, complete counters and nondecreasing aggregate totals. A basket change restarts the five-reading clock. The latest reading must be under 70 minutes old. Twitch needs samples bracketing the same interval, no gap above eight minutes, one broadcast ID, a current reading under ten minutes old and secondary confirmation throughout. Poll times measure observation time. They cannot eliminate platform reporting lag. Data history is rolling and the page shows the latest window only.

A match is a quality check. To estimate weights, obtain permitted simultaneous creator histories including quiet periods, assess overlap selection bias, choose fixed units per platform and validate realized contributions on a later period. Avoid adjusting individual weights to force equal contributions. Address extreme small-denominator losses and missing data during a position before real settlement.
