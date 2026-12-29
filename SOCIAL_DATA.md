# Heatwave social data

Updated December 29, 2026. The [Twitch board](http://localhost:3000/streams) and [social dashboard](http://localhost:3000/social) work without developer registration or paid API calls in the default configuration. YouTube is optional. X imports stay local. No social count affects the practice ledger.

## Creator Index v1

Each eligible broadcast starts at 100 on a rolling basis. Take the latest confirmed IVR audience, divide by the IVR count closest to 15 minutes earlier and multiply by 100. Display two decimals. Use the timestamps in the expanded row because collection intervals vary. A zero starting count is undefined. Small baselines can magnify changes. The comparison window and data checks are shared with Twitch movement below. The index looks backward. Higher or lower calls look forward and still use the recorded viewer counts.

The browser calculator can average two or more platform scores for one creator using the same start and end time. Keep the source mix fixed. Require every selected starting count to be positive and every end count to be present. Round only the final average. Never add concurrent viewers to plays. Cumulative counters tend to rise and are sensitive to upload age. A mixed example is an educational comparison, unsuitable for settlement.

No YouTube API or feed counter enters an automatic score. Review [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) on derived metrics before any expansion. The public score uses Twitch alone, regardless of the calculator selection. Social screens do not fetch article market data. The keyless Compose pilot skips the legacy article collector and lists Twitch and YouTube on the coverage page. The full stack retains legacy practice and existing positions.

## Major platforms

The [dashboard](http://localhost:3000/social) leads with TikTok, YouTube and links to live Twitch audiences. Visitors choose when to load a third-party TikTok embed. Heatwave does not read the iframe. The [official profile metadata endpoint](https://developers.tiktok.com/docs/en/embed-creator-profiles) recognized all 20 handles on December 29 after one retry. This only checks profile availability. Review account ownership and handle changes before using any data for decisions.

### Keyless proof of concept

| Source | Tested December 29, 2026 | Coverage limits |
| --- | --- | --- |
| TikTok | MrBeast profile embed supplied 10 video play counts, 151.4M followers and 1.6B likes. Video 7720003025216998670 showed 16.9M plays in both the embed and the individual page. | Same upstream, rounded counters. A profile can include pinned videos. No estimate of total reach. |
| Facebook | MrBeast’s public English Page metadata gave 60,957,939 followers and 13,904,287 talking about this. | Neither measures video views. Check [Meta automated collection restrictions](https://about.fb.com/news/2021/04/how-we-combat-scraping/). |
| Instagram | MrBeast profile embed exposed 91,895,962 followers and 542 posts. | Direct profile redirected to login. No Reel plays established here. |
| YouTube | The keyless Atom check returned 144 upload entries on 10 of 16 mapped channels. | Six checks failed. Two returned HTTP 503 on follow-up. Treat partial coverage separately from zero views. |
| Pornhub | [Annual report coverage](https://manofmany.com/culture/dating/pornhub-year-in-review) published December 16. Six reported view counts next to global search ranks. | The original site refused direct access. View accumulation period is unclear. |
| OnlyFans | [Ranking.bio](https://ranking.bio/en/guides/most-liked-onlyfans-creators) on October 20. Six highest like counts among 49,345 active accounts in its directory. | Independent sample. No platform-wide rank, verified view counts or revenue. |

### Tracking changes

- [Pilot setup](README.md#run-the-keyless-pilot) enables the optional Atom reader and turns off community collectors. Keep `HEATWAVE_COMMUNITY=off` on both API and social worker, and omit the sky worker. The override uses a Compose profile for this. In the pilot `/social-ready` requires every pinned YouTube channel, and `/streams-ready` checks Twitch separately. A single channel failure can degrade readiness while other channels keep serving data.
- YouTube saves up to 25 raw readings per current video over 24 hours, matched by channel, video ID, upload timestamp and source mode. New uploads never inherit previous counts from the same list position. Missing readings are skipped. Gaps over 90 minutes break the plotted line. A reading is timestamped at collection. The upstream counter may have changed earlier. Existing cache rows upgrade on refresh. The dashboard presents historical counts separately from the practice ledger.
- Twitch ranks net viewer changes between a recent reading and the nearest reading 15 minutes earlier, within 90 seconds. Both services must agree on direction, including flat readings. Broken sessions, gaps over eight minutes and missing comparisons suppress the metric. Zero means observed flat. The movement ranking has no effect on calls.
- For private TikTok file comparisons, enter the actual capture interval in hours to estimate plays per hour. Only matching IDs qualify. Negative revisions remain visible without a rate. Missing and newly observed clips stay separate. The latest file can become the next baseline. Browser imports remain unverified.

### Private tools

From `apps/beta` with Node 24. TikTok, Facebook and Instagram page formats can change. Open authorized UTF-8 page source files on the dashboard or run the private command below. Use the original HTML response, not a screenshot or a full browser archive. It extracts allowlisted counters and identifiers without running HTML. The browser keeps imports in tab memory only. Two files must share platform, handle and numeric account ID. Check the dates yourself. Only exact matching TikTok video IDs produce changes. Clearing the panel discards both readings.

```sh
node scripts/collect.mjs --file /private/page.html
node scripts/report.mjs /private/annual-report.html
```

For operators with explicit automated data collection permission from the platform, `node scripts/collect.mjs --authorized-fetch PLATFORM HANDLE ACCOUNT_ID [VIDEO_ID]` performs one unauthenticated GET. Use TikTok, Instagram or Facebook for PLATFORM and omit the @. VIDEO_ID is optional for TikTok only. Pin IDs from authorized snapshots. No redirect following, account cookies, alternate domains, challenge handling or scheduled scraping. A blocked, stale, malformed or mismatched response produces no observation. The private command prints JSON to stdout. It never updates the public service. The network mode was fixture tested. The file path was tested against actual HTML. Confirm usage and redistribution rights before launch.

`node scripts/report.mjs` can fetch the public article and rebuild the six-row annual file. The parser checks the edition and row structure before replacement. Review the diff and rebuild the frontend. The OnlyFans sample is manually curated. No adult media, biographies, credentials or subscriber lists are ingested by the app. Older research sources remain under More sources and Community mentions.

## December 29 field checks

| Feed | Current responses | Observed activity in the first sweep |
| --- | --- | --- |
| Twitch | 45 of 45 channels | Six live, all six within the comparison tolerance |
| Dailymotion | 20 of 20 creators | 241 title matches across 19 creators including four each for Clavicular and Sophie Rain |
| PeerTube via Sepia Search | 20 of 20 | Six video matches across three creators |
| Lemmy via lemmy.world | 20 of 20 | 26 post matches across six creators |
| Hacker News via Algolia | 20 of 20 | 22 story or comment matches across four creators |

Each search samples up to 90 days. Result caps per creator are 50 for Dailymotion, 20 each for PeerTube and Lemmy, and 40 for Hacker News. These are creator–item pairs. One clip can mention two creators and reposts can inflate counts. Search ranking and coverage change between checks. Dailymotion tracks matching titles because of its [view field changes](https://developers.dailymotion.com/changelog/api-deprecation-views-legacy-fields). Never interpret matches as views or unique people. The social worker schedules searches about every six hours with backoff on failures.

## Twitch practice rules

The stream worker checks pinned channel IDs and logins via [IVR](https://api.ivr.fi/v2/twitch/user?login=kaicenat) about every five minutes. Five channels link to existing markets. Offline channels have no viewer count. Live channels get a second check via [DecAPI](https://docs.decapi.me/cached-endpoints). Both services can cache results and may share an upstream. The timestamps describe when Heatwave collected each reading. Confirm commercial permissions and measure delays before a public launch.

A call uses the displayed IVR reading less than six minutes old. DecAPI must be within the larger of 20 viewers or 15% of IVR. Compare the first reading at or after 15 minutes from the click, allowing up to seven extra minutes. A missing baseline, different stream, offline interval, disagreement, unconfirmed sample or gap over eight minutes voids the call. Ties and voids do not affect accuracy. Reopen the board before the starting sample leaves the 24-hour window. Up to 100 calls stay in this browser and can be edited by the visitor. Never use this game for prizes or financial settlement.

## December 28 field checks

| Source | What worked | Limitation |
| --- | --- | --- |
| YouTube | The public channel feeds returned 231 per-video view counters across 16 reviewed channel IDs. | Snapshot only. Counts accumulate over the lifetime of a video. Four creators had no pinned channel, including RAIN and CLAV. |
| Mastodon | All 20 hashtags returned six complete days from December 22 through 27 UTC. Seven registered activity. Of 77 uses, 56 were #jakepaul. | This is one server’s view of public tags. A name can mean something else. |
| Bluesky | A 675-second observation, including a short replay, processed 207,331 public post commits and matched one Jake Paul post. A restart resumed coverage to 743 seconds with no detected gap or duplicate match. | Commits include updates and deletions. This small sample cannot establish daily volume. |
| X | An unauthenticated recent-search call returned HTTP 401. The private CSV flow was browser-tested with synthetic rows. | A visible number on an individual post does not provide a stable data feed. |
| TikTok | Public oEmbed returned profile or video embed data on three test URLs. | The returned metadata contained no numeric view or engagement counters. |

These measurements describe a single test environment. They are not availability guarantees. No creator tokens, paid endpoints, retained raw posts or production deployments were used in the checks. Authenticated Meta, TikTok and YouTube Data API paths have **fixture tests only**.

## Operator setup

The [Compose stack](docker-compose.yml) starts one periodic `social-worker`, one `stream-worker` and one continuous `sky-worker`. Each uses the same local SQLite volume as the private API. Run one instance of each writer. Browser requests only read snapshots. A visitor cannot choose a network destination or trigger a refresh.

- **Bluesky** uses one [Jetstream v2](https://bsky.network/docs/jetstream/) connection filtered to post commits. This can consume substantial bandwidth and CPU even if mentions are rare. Measure traffic before choosing a hosting plan. On a metered host use `docker compose up -d --build api worker social-worker stream-worker web` on a fresh stack to omit the stream, or stop it with `docker compose stop sky-worker`. The social readiness check will then report degraded coverage.
- **Mastodon** uses the [public tag endpoint](https://docs.joinmastodon.org/methods/tags/#get) on mastodon.social. It polls about every six hours and after UTC rollover. Unknown tags may return HTTP 200 with an empty ID. Such responses are rejected, along with incomplete windows, mismatched names, duplicate dates and inconsistent counts.
- **YouTube** is off by default. For a public pilot choose `HEATWAVE_YOUTUBE_MODE=data_api` and supply a restricted `YOUTUBE_API_KEY` to the social worker only. Restart the API and social worker with the same mode. A normal hourly refresh uses three list calls per channel, or 1,152 units per day for 16 channels before retries, within the [standard 10,000-unit allocation](https://developers.google.com/youtube/v3/determine_quota_cost). Check actual project limits. The optional `HEATWAVE_YOUTUBE_MODE=atom` path uses [public channel syndication](https://developers.google.com/youtube/v3/guides/push_notifications) without a key. Enable it only where permitted. The view extension can disappear. There is no automatic fallback or mixing across modes. Review [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) before publishing. Counters stay attached to their videos and never enter derived metrics.
- **X** uses no server credentials or collection. [X API reads are metered](https://docs.x.com/x-api/getting-started/pricing). The browser accepts an authorized UTF-8 CSV of up to 1,000 posts and 2 MiB. Include `Post ID` or `Tweet permalink` and `Impressions` or `Views`. Keep identifiers as text. Rows with duplicates, conflicting links or invalid counts fail validation. No cookie import, upload or background lookup occurs. Imported numbers are unverified.

After starting the stack, inspect the read model and internal health separately.

```sh
docker compose logs --tail=60 social-worker sky-worker stream-worker
docker compose exec api python -c "import requests; r=requests.get('http://localhost:8000/social-ready', timeout=5); print(r.status_code,r.json())"
curl --fail http://localhost:3000/api/social
curl --fail http://localhost:3000/api/coverage
curl --fail http://localhost:3000/api/streams
docker compose exec api python -c "import requests; print(requests.get('http://localhost:8000/streams-ready', timeout=5).json())"
```

`/social-ready` reports fresh creator counts by provider and how many signals are confirmed. Search samples appear separately in `searchFresh` and do not gate social readiness. `/streams-ready` returns 503 if a channel lacks a current check or any live count fails comparison. All channels offline can still be healthy. Check [coverage](http://localhost:3000/credits#coverage) to distinguish active channels from current responses. HTTP 200 can still mean zero qualifying signals. This endpoint is independent of API liveness and practice-market readiness.

## How to interpret the data

- The Bluesky stream counts public posts and replies containing reviewed aliases. It excludes URLs, handles, plain reposts and old imports. Ambiguous words including KSI and Clavicular need additional context. Edits and deletions can revise history. Service observation time governs the window. Hashed account and post identifiers are pseudonymous. The running writer prunes observations older than eight days. Treat snapshots and backups as private and set retention separately.
- The last contiguous window grows up to 24 hours. A disconnect or more than 90 seconds without an update flags stale data. The worker requests inclusive replay from its last committed cursor. Losing that boundary, an expired cursor or a prolonged gap restarts coverage. Only fully observed UTC days qualify for comparison. Expect two complete days following initial startup before a confirmed signal is possible.
- The daily signal compares each source’s change in distinct accounts from two days ago to yesterday. The experimental minimum is 10 accounts per day **on each source**. Agreement yields up, down or flat. One qualifying source, disagreement, missing days and low samples cannot produce a shared direction. No audiences are added across platforms. Counts may include bots, coordinated activity and unrelated names. This rule screens out thin samples. It cannot establish authenticity.
- Failed periodic refreshes flag stale or unavailable observations. A transient outage can leave the most recent snapshot visible with its original time. Hard failures such as an identity mismatch discard that result. If workers stop, Mastodon expires from current status after 12 hours or a date mismatch, YouTube after two hours. Periodic snapshots older than seven days are hidden and discarded by the running collector. Source cooldowns survive restarts. Missing numbers stay null. A verified zero remains zero.

## Which additional sources are viable

| Platform | What is accessible | Approval and limits |
| --- | --- | --- |
| Instagram | [Business Discovery](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-facebook-login/business-discovery) can return public follower and media counts plus likes, comments and Reel views from eligible professional accounts. | Heatwave needs an authorized professional account through Facebook Login. Target creators do not individually have to authorize these public fields. Personal accounts, age-gated accounts and hidden counts limit coverage. The [Reel view field](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media) includes paid views and can include Facebook cross-posts. Never sum it with Facebook views. |
| Instagram with owner consent | [Media Insights](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights) offers organic views, reach and interactions on supported media. | A separate owner-authorized integration is needed for these private metrics. The pilot command only implements Business Discovery. |
| Facebook | [Page Insights](https://developers.facebook.com/docs/graph-api/reference/insights) exposes daily media views, unique media viewers and separate paid and organic three-second video plays. A short video may qualify near completion. | Requires an eligible managed Page and an authorized Page token. All-content media views include ads. [Public embeds](https://developers.facebook.com/docs/graph-api/reference/oembed-post) do not provide Page Insights. |
| TikTok | The [Display API](https://developers.tiktok.com/docs/en/display-api-get-started) returns consenting creators’ [video counters](https://developers.tiktok.com/docs/en/tiktok-api-v2-video-object) and optional [account stats](https://developers.tiktok.com/docs/en/tiktok-api-v2-get-user-info). | Requires app approval and user OAuth. [Research Tools](https://developers.tiktok.com/docs/en/research-api-faq) exclude commercial users. [TikTok One](https://business-api.tiktok.com/portal/docs/get-tto-public-media-insights/v1.3) has a separate marketplace-member route with partner access. Its cost and eligibility for this app are unconfirmed. |
| OnlyFans | Creator-side statistics distinguish visitors, engagement and subscriptions. The review found no documented official public analytics API or standard export schema. | Evidence about the absence of a public API is [third-party](https://docs.fansapi.com/compliance), as is the [dashboard guide](https://onlystack.com/blog/onlyfans-analytics). Current first-party terms could not be verified. No collector, session credentials or subscriber data. Treat voluntarily supplied totals as private and self-reported. |

## Test an authorized account privately

Run [creator_probe.py](apps/api/creator_probe.py) from `apps/api` with the beta dependencies installed. It prints one JSON result to standard output. Run it in a private terminal with secrets injected through environment variables. Do not put tokens in command arguments, frontend variables, URLs, commits, CI output or screenshots. The beta web server has no route to these commands.

| Check | Required environment | Access |
| --- | --- | --- |
| `python creator_probe.py instagram mrbeast` | `INSTAGRAM_GRAPH_ACCESS_TOKEN`, `INSTAGRAM_BUSINESS_ACCOUNT_ID` | [Facebook user token](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/business_discovery) with `instagram_basic`, `instagram_manage_insights`, `pages_read_engagement` and the caller’s connected professional account ID. Extra permissions can apply to Business Manager roles. Verify the target identity independently, then repeat with `--expected-id` and the verified numeric ID. The first lookup is unpinned. |
| `python creator_probe.py facebook` | `FACEBOOK_PAGE_TOKEN`, `FACEBOOK_PAGE_ID` | A Page token issued to someone with ANALYZE access and `read_insights`, `pages_read_engagement` and Page discovery permission `pages_show_list`. Preserve the API’s reporting timestamps. |
| `python creator_probe.py tiktok` | `TIKTOK_ACCESS_TOKEN`, `TIKTOK_OPEN_ID` | Scopes `user.info.basic`, `user.info.stats` and `video.list`. The reader checks the consented app-specific open ID before requesting up to 20 videos. |

The commands do not enroll customers or refresh tokens. Before wider use, verify the exact use case with each platform, implement consent and revocation, encrypted token storage and rotation, account binding and deletion, and complete the relevant approval process. [Meta Advanced Access](https://developers.facebook.com/docs/insights/overview/) requires App Review and Business Verification. No entitlement to republish analytics or use them in financial contracts is assumed.

For the pilot, test official YouTube reads and Instagram Business Discovery on a small reviewed set. Compare coverage with creator dashboards where permission is available. Measure missing samples, stale intervals, identity changes, paid amplification and counter revisions over several weeks before considering any change in market inputs.
