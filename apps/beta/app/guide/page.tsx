import Link from "next/link";
import { ArrowRight } from "lucide-react";
export const metadata = {title:"How it works"};

export default function Guide() {
  return <main className="article">
    <span className="eyebrow">Heatwave guide</span>
    <h1>How creator markets work</h1>
    <p>Each market tracks daily views of one creator’s English Wikipedia article. A spike can follow a video, a controversy or a news story. Views tell you how much attention the article received. They can’t tell you whether people liked what they saw.</p>
    <h2>Make your first call</h2>
    <p>Open <Link href="/markets">Markets</Link> and choose a creator. Take a <strong>long</strong> position if you expect more daily views, or a <strong>short</strong> if you expect fewer. Your practice account starts with 10,000 credits. Credits have no cash value.</p>
    <p>In <Link href="/portfolio">Portfolio</Link>, close a position whenever a count is available. Daily observations can take a day or two to arrive. If you’d like to see a result immediately, <Link href="/replay">replay past moves</Link> without using credits.</p>
    <h2>What a trade earns</h2>
    <p>Suppose you go long with 1,000 credits at 5,000 views. You close at 6,000 views. The 20% increase earns 200 credits before fees. With a 0.25 credit fee on each side, you earn <strong>199.50 credits</strong>. A short would lose 200.50 credits.</p>
    <p>Each fee is 0.025% of the original stake, rounded to the nearest hundredth with a 0.01 minimum. The return uses the percentage change since entry, reversed for shorts. You can lose at most your stake plus the entry fee. There’s no leverage, funding charge or automatic close.</p>
    <h2>Where the numbers come from</h2>
    <p>We check Wikimedia every six hours for complete UTC days, using its user pageview category across all access methods. These counts can include repeat visits. They exclude other language editions, social posts and follower totals.</p>
    <p>The chart shows up to 90 days. Point to a date or use the arrow keys to see its count. The percentage compares that day with the previous UTC day. A missing or zero baseline shows a dash. The market’s source link lets you inspect the underlying observations.</p>
    <p>We check article identity, timestamps and continuity before updating. A failed check, a refresh more than 12 hours old, or a count more than two UTC days behind pauses new trades. An older verified count remains visible with a warning. Closing against it takes explicit confirmation.</p>
    <h2>Where your information lives</h2>
    <p>Your practice positions and watchlist stay in this browser. Clearing site data removes them. Resetting the portfolio erases practice trades only. The optional waitlist stores your email address, opt-in time and consent version on our server for a future invitation.</p>
    <p>Heatwave is an independent simulator. Featuring a creator doesn’t imply endorsement. See <Link href="/credits">data and photo credits</Link>.</p>
    <Link className="action" href="/markets">Explore markets <ArrowRight size={17}/></Link>
  </main>;
}
