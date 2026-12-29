import Link from "next/link";
import {IndexBoard} from "@/components/IndexBoard";
import Calculator from "./Calculator";
import "./index.css";
export const metadata={title:"Creator Index · How it works"};
export default function IndexPage(){
  return <main className="beta-container index-page">
    <div className="eyebrow">Heatwave · Methodology 01</div>
    <h1>Creator Index</h1>
    <p><Link className="accent" href="/research">V3 research · Check both sides and platform coverage →</Link></p>
    <Link className="accent" href="/momentum">Explore V2 · Hourly momentum, prices and funding →</Link>
    <p className="ix-intro">Start at 100. A reading of 120 means the audience grew 20%. A reading of 90 means it fell 10%.</p>
    <div className="ix-columns">
      <section className="ix-explain">
        <h2>One calculation</h2>
        <div className="ix-formula">End ÷ Start × 100</div>
        <p>Write down the audience at the start. Check the same broadcast 15 minutes later. Divide the second count by the first and multiply by 100.</p>
        <p><b>Twitch</b> · 12,000 ÷ 10,000 × 100 = <b>120</b></p>
        <h2>Trying two platforms?</h2>
        <p>Calculate each separately, then take the average. A large channel gets the same weight as a small one.</p>
        <p><b>YouTube</b> · 110,000 ÷ 100,000 × 100 = <b>110</b></p>
        <p>Combined example · (120 + 110) ÷ 2 = <b className="accent">115</b></p>
        <p>That means 15% average growth. Video views accumulate, while live audiences can shrink. The score measures changes in counters, not unique people.</p>
      </section>
      <Calculator/>
    </div>
    <IndexBoard/>
    <section className="ix-notes">
      <h2>What goes into the live number?</h2>
      <p><b>Twitch only.</b> Every channel has its own rolling 15-minute reading. We use IVR’s concurrent viewers, checked against DecAPI. Open any row to see the exact counts, UTC times and source link. Public counters can lag or display rounded values.</p>
      <p>We choose the closest start within 90 seconds of the target. The end must be less than six minutes old. A gap over eight minutes, a stream restart, an offline interval or an unconfirmed reading breaks the window. The two services must agree within 15% of IVR or 20 viewers, whichever is larger, and show the same direction.</p>
      <p><b>Missing stays blank.</b> No score is published without a positive starting count and a valid end. A small starting audience can produce a large move. The index describes the last interval. <Link href="/streams">Practice calls</Link> predict the next one using viewer counts.</p>
      <p><b>YouTube</b> has separate <Link href="/social">video counters</Link> where enabled. Automated use in a combined score needs permission. The calculator supports your own YouTube, TikTok, Instagram and Facebook readings. The public index never substitutes Wikipedia or another source.</p>
    </section>
  </main>
}
