# Heatwave social data

Reviewed December 28, 2026. The beta has two keyless collectors, an optional YouTube collector and a local X import. Three additional private commands test official authenticated APIs. The [social dashboard](http://localhost:3000/social) displays public observations separately from the article-based practice market. No social count enters settlement or the practice ledger.

## What the live checks established

| Source | What worked | Limitation |
| --- | --- | --- |
| YouTube | The public channel feeds returned 231 per-video view counters across 16 reviewed channel IDs. | Snapshot only. Counts accumulate over the lifetime of a video. Four creators had no pinned channel, including RAIN and CLAV. |
| Mastodon | All 20 hashtags returned six complete days from December 22 through 27 UTC. Seven registered activity. Of 77 uses, 56 were #jakepaul. | This is one server’s view of public tags. A name can mean something else. |
| Bluesky | A 675-second observation, including a short replay, processed 207,331 public post commits and matched one Jake Paul post. A restart resumed coverage to 743 seconds with no detected gap or duplicate match. | Commits include updates and deletions. This small sample cannot establish daily volume. |
| X | An unauthenticated recent-search call returned HTTP 401. The private CSV flow was browser-tested with synthetic rows. | A visible number on an individual post does not provide a stable data feed. |
| TikTok | Public oEmbed returned profile or video embed data on three test URLs. | The returned metadata contained no numeric view or engagement counters. |

These measurements describe a single test environment. They are not availability guarantees. No creator tokens, paid endpoints, retained raw posts or production deployments were used in the checks. Authenticated Meta, TikTok and YouTube Data API paths have **fixture tests only**.

## Operator setup

The [Compose stack](docker-compose.yml) starts one periodic `social-worker` and one continuous `sky-worker`. Each uses the same local SQLite volume as the private API. Run one instance of each writer. Browser requests only read snapshots. A visitor cannot choose a network destination or trigger a refresh.

- **Bluesky** uses one [Jetstream v2](https://bsky.network/docs/jetstream/) connection filtered to post commits. This can consume substantial bandwidth and CPU even if mentions are rare. Measure traffic before choosing a hosting plan. On a metered host use `docker compose up -d --build api worker social-worker web` on a fresh stack to omit the stream, or stop it with `docker compose stop sky-worker`. The social readiness check will then report degraded coverage.
- **Mastodon** uses the [public tag endpoint](https://docs.joinmastodon.org/methods/tags/#get) on mastodon.social. It polls about every six hours and after UTC rollover. Unknown tags may return HTTP 200 with an empty ID. Such responses are rejected, along with incomplete windows, mismatched names, duplicate dates and inconsistent counts.
- **YouTube** is off by default. For a public pilot choose `HEATWAVE_YOUTUBE_MODE=data_api` and supply a restricted `YOUTUBE_API_KEY` to the social worker only. Restart the API and social worker with the same mode. A normal hourly refresh uses three list calls per channel, or 1,152 units per day for 16 channels before retries, within the [standard 10,000-unit allocation](https://developers.google.com/youtube/v3/determine_quota_cost). Check actual project limits. The optional `HEATWAVE_YOUTUBE_MODE=atom` path uses [public channel syndication](https://developers.google.com/youtube/v3/guides/push_notifications) without a key. Enable it only where permitted. The view extension can disappear. There is no automatic fallback or mixing across modes. Review [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) before publishing. Counters stay attached to their videos and never enter derived metrics.
- **X** uses no server credentials or collection. [X API reads are metered](https://docs.x.com/x-api/getting-started/pricing). The browser accepts an authorized UTF-8 CSV of up to 1,000 posts and 2 MiB. Include `Post ID` or `Tweet permalink` and `Impressions` or `Views`. Keep identifiers as text. Rows with duplicates, conflicting links or invalid counts fail validation. No cookie import, upload or background lookup occurs. Imported numbers are unverified.

After starting the stack, inspect the read model and internal health separately.

```sh
docker compose logs --tail=60 social-worker sky-worker
docker compose exec api python -c "import requests; r=requests.get('http://localhost:8000/social-ready', timeout=5); print(r.status_code,r.json())"
curl --fail http://localhost:3000/api/social
```

`/social-ready` reports fresh creator counts by provider and how many signals are confirmed. HTTP 503 means at least one enabled feed lacks current coverage. HTTP 200 can still mean zero qualifying signals. This endpoint is independent of API liveness and practice-market readiness.

## How to interpret the data

- The stream counts public posts and replies containing reviewed aliases. It excludes URLs, handles, plain reposts and old imports. Ambiguous words including KSI and Clavicular need additional context. Edits and deletions can revise history. Service observation time governs the window. Hashed account and post identifiers are pseudonymous. The running writer prunes observations older than eight days. Treat snapshots and backups as private and set retention separately.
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
