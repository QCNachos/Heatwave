import Link from "next/link";
import { ArrowUpRight, Radio, Activity } from "lucide-react";
import Wave from "@/components/Wave";
import {IndexBoard} from "@/components/IndexBoard";
import VideoBoard from "@/components/VideoBoard";
export default function Home(){
  return <main>
    <section className="hero">
      <Wave/>
      <div className="beta-container hero-grid">
        <div className="pitch">
          <div className="eyebrow"><Activity size={18}/> Heatwave Creator Index</div>
          <h1>Catch the next<br/><span>viral wave.</span></h1>
          <p>Follow live audiences on Twitch. Every creator starts at 100. A move to 110 means 10% more viewers over the last 15 minutes.</p>
          <div className="cta-row">
            <Link className="action" href="/trade"><Radio size={16}/> Trade V4</Link>
            <Link className="secondary" href="/creator-index">Check the math <ArrowUpRight size={16}/></Link>
          </div>
          <small><Link href="/streams" className="accent">Make a call</Link> · <Link href="/momentum" className="accent">Try Momentum V2 · Replay longs and shorts ↗</Link></small>
        </div>
        <IndexBoard home/>
      </div>
    </section>
    <VideoBoard/>
  </main>;
}
