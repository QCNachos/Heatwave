import Link from "next/link";
import { ArrowRight } from "lucide-react";
export const metadata = {title:"How it works"};

export default function Guide() {
  return <main className="article">
    <span className="eyebrow">Heatwave guide</span>
    <h1>How Heatwave works</h1>
    <p>Try <Link href="/momentum">Momentum V2</Link> to compare hourly activity, adjust platform weights and replay both sides of a paper trade.</p>
    <p>Start with the <Link href="/creator-index">Creator Index</Link>. Divide the current Twitch audience by the count 15 minutes ago and multiply by 100. A reading of 110 means the audience grew by 10%. The calculator lets you check both single and multi-platform examples.</p>
    <p>Explore <Link href="/streams">live audiences</Link> to predict the next 15 minutes. Use <Link href="/social?platform=youtube">YouTube history</Link> to inspect individual video counters separately.</p>
    <h2>Separate article simulator</h2>
    <p>In the original practice area, each market tracks daily views of one creator’s English Wikipedia article. A spike can follow a video, a controversy or a news story. Views tell you how much attention the article received. They can’t tell you whether people liked what they saw.</p>
    <h2>Practice with article views</h2>
    <p>Open <Link href="/markets">Markets</Link> and choose a creator. Take a <strong>long</strong> position if you expect more daily views, or a <strong>short</strong> if you expect fewer. Your practice account starts with 10,000 credits. Credits have no cash value.</p>
    <p>In <Link href="/portfolio">Portfolio</Link>, close a position whenever a count is available. Daily observations can take a day or two to arrive. If you’d like to see a result immediately, <Link href="/replay">replay past moves</Link> without using credits.</p>
    <h2>What a trade earns</h2>
    <p>Suppose you go long with 1,000 credits at 5,000 views. You close at 6,000 views. The 20% increase earns 200 credits before fees. With a 0.25 credit fee on each side, you earn <strong>199.50 credits</strong>. A short would lose 200.50 credits.</p>
    <p>Each fee is 0.025% of the original stake, rounded to the nearest hundredth with a 0.01 minimum. The return uses the percentage change since entry, reversed for shorts. You can lose at most your stake plus the entry fee. There’s no leverage, funding charge or automatic close.</p>
    <h2>Where the numbers come from</h2>
    <p>We check Wikimedia every six hours for complete UTC days, using its user pageview category across all access methods. These counts can include repeat visits. They exclude other language editions, social posts and follower totals.</p>
    <p>The chart shows up to 90 days. Point to a date or use the arrow keys to see its count. The percentage compares that day with the previous UTC day. A missing or zero baseline shows a dash. The market’s source link lets you inspect the underlying observations.</p>
    <p>We check article identity, timestamps and continuity before updating. A failed check, a refresh more than 12 hours old, or a count more than two UTC days behind pauses new trades. An older verified count remains visible with a warning. Closing against it takes explicit confirmation.</p>
    <h2>Predict a live audience</h2>
    <p>Choose a Twitch channel on <Link href="/streams">Live audiences</Link>. Make a free higher or lower call on its viewer count. We compare the displayed IVR observation with the first check at least 15 minutes after your call. Checks run about every five minutes. The next check can arrive up to seven minutes after the target.</p>
    <p>We compare IVR to DecAPI and allow a difference up to 15% of IVR’s count or 20 viewers, whichever is larger. Neither service guarantees independent data. We void the call if the stream changes, a check lacks agreement or more than eight minutes separate samples. Ties and voids do not change your score. Revisit within 24 hours to record the result. Your last 100 calls stay in your browser.</p>
    <h2 id="social">How we measure social activity</h2>
    <p>Open <Link href="/social">Social feeds</Link> and select a creator. TikTok opens a third-party profile only when requested. The TikTok list is alphabetical. The YouTube list compares cumulative views of the latest sampled uploads, which can differ in age. Historical examples and published rankings do not refresh. OnlyFans ranks come from a directory sample. Pornhub ranks measure searches, separately from reported views.</p>
    <p>Compare two authorized HTML files in the same tab. The importer checks the platform, account ID and handle, and matches individual TikTok videos by ID. Files are unverified. No private import affects any market or ranking.</p>
    <p>For Dailymotion, PeerTube and Lemmy we look for names in titles. For Hacker News we also check comments. We search up to 50 recent results per query and count distinct matching items published within the past 90 days. Reposts can count separately. Some names are ambiguous. The search samples cannot estimate total popularity. A zero means no observed matches. A dash means missing data. These are research signals and never move a practice position.</p>
    <p><strong>Bluesky</strong> counts posts and replies whose text matches a creator’s name or alias. One person with several accounts can count more than once. We exclude links, handles and plain reposts. A gap restarts the rolling window. A short window can miss most of a day’s activity. Edits and deletions can change earlier counts.</p>
    <p><strong>Mastodon</strong> shows the last six complete UTC days reported by one server. A tag can have another meaning, especially #ksi or #clavicular. Open the tag data to check the daily numbers.</p>
    <p><strong>Daily signal.</strong> We compare each platform’s distinct account counts for the two most recent complete UTC days. Both must be current, cover both days and record at least 10 accounts per day on each platform. If the changes point the same way, the signal shows rising, falling or steady. The threshold is experimental. It cannot rule out bots, coordinated posts or ambiguous names.</p>
    <p><strong>YouTube</strong> displays cumulative views of individual videos on mapped channels where enabled. Comparing videos of different ages can be misleading. Some channels may be inactive or unavailable.</p>
    <p><strong>X</strong> supports private, local inspection of individual posts from an authorized CSV. Only the selected tab reads the file. Clear it or leave the page to discard the imported metrics. We can’t verify a file’s origin.</p>
    <h2>Where your information lives</h2>
    <p>Your practice positions and watchlist stay in this browser. Clearing site data removes them. Resetting the portfolio erases practice trades only. The optional waitlist stores your email address, opt-in time and consent version on our server for a future invitation.</p>
    <p>Heatwave is an independent simulator. Featuring a creator doesn’t imply endorsement. See <Link href="/credits">data and photo credits</Link>.</p>
    <Link className="action" href="/creator-index">Explore the index <ArrowRight size={17}/></Link>
  </main>;
}
