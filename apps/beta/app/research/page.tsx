import Link from "next/link";
import {Comparison, Coverage, Weights} from "./Study";
import "../momentum/lab.css";
export const metadata={title:"Creator Index V3 · Research"};
export default function Research(){
  return <main className="beta-container mo">
    <div className="eyebrow">Heatwave / V3 research</div>
    <h1>Do shorts have an edge?</h1>
    <p>Frequent small wins can hide a single large loss. Change how much you put into each trade and see how the same hours look from both sides.</p>
    <Comparison/>
    <section>
      <div className="eyebrow">01 / Cross-platform comparison</div>
      <h2>What does 60% really buy?</h2>
      <p>Choose the relative size of the two platform scores. A weight sets how much one point counts. The share shows how much each platform actually moves the index at that mix.</p>
      <Weights/>
    </section>
    <section>
      <div className="eyebrow">02 / Coverage pilot</div>
      <h2>Who can we measure together?</h2>
      <p>Each row pairs a Twitch account with a YouTube channel. A match requires five hourly readings of the same video basket and a continuous, independently checked live stream across those hours. An offline channel has no usable live reading.</p>
      <Coverage/>
      <p>Research only. No automatic cross-platform prices. A match checks timing and coverage. It cannot establish that a video view and a viewer-hour are equivalent.</p>
      <Link href="/momentum">Open the V2 calculator and trade replay →</Link>
    </section>
  </main>;
}
