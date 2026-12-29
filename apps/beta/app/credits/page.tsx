import Coverage from "@/components/Coverage";
import portraits from "@/lib/portraits.json";
export const metadata = {title:"Sources & credits"};

export default function Credits() {
  return <main className="article">
    <h1>Sources &amp; credits</h1>
    <Coverage/>
    <h2>Daily views</h2>
    <p>Daily English Wikipedia pageview data comes from the <a href="https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html">Wikimedia Analytics API</a> under <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>. Each market links to its source series.</p>
    <h2>Social activity</h2>
    <p>Public text mentions come from <a href="https://bsky.network/docs/jetstream/">Bluesky Jetstream</a>. Hashtag counts come from the <a href="https://docs.joinmastodon.org/methods/tags/">Mastodon tag API</a> on mastodon.social. The video panel links to the original uploads and identifies its <a href="https://www.youtube.com/">YouTube</a> source. X analytics come only from the file you select.</p>
    <p>Video and discussion samples come from <a href="https://www.dailymotion.com/">Dailymotion</a>, <a href="https://sepiasearch.org/">PeerTube via Sepia Search</a>, <a href="https://lemmy.world/">Lemmy.world</a> and <a href="https://hn.algolia.com/">Hacker News via Algolia</a>. Counts describe only the results checked.</p>
    <p>Public Twitch readings are collected through the third-party services <a href="https://api.ivr.fi/v2/twitch/user?login=kaicenat">IVR</a> and <a href="https://docs.decapi.me/">DecAPI</a>. Heatwave has no affiliation with these services or Twitch. The counts may lag.</p>
    <h2>Creator portraits</h2>
    <p>These Wikimedia Commons thumbnails identify the people behind the article titles. We display them in circular frames. Each file retains its original license. Heatwave is independent of the creators and the Wikimedia Foundation.</p>
    <ul>{Object.entries(portraits).map(([symbol,p]) => <li key={symbol}><strong>{symbol}</strong> · <a href={p.source}>{p.title}</a> by {p.author} · <a href={p.licenseUrl}>{p.license}</a></li>)}</ul>
  </main>;
}
