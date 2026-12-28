import Link from "next/link";
import { ArrowUpRight, Radio, Activity, ArrowRight } from "lucide-react";
import Wave from "@/components/Wave";
import { Board, Preview } from "@/components/Markets";

export default function Home() {
  return <main>
    <section className="hero">
      <Wave/>
      <div className="beta-container hero-grid">
        <div className="pitch">
          <div className="eyebrow"><Activity size={18} strokeWidth={2.5}/> Creator attention markets</div>
          <h1>Trade the next<br/><span>viral wave.</span></h1>
          <p>Track social buzz across creators. Practice going long or short on daily Wikipedia views with 10,000 credits.</p>
          <div className="cta-row">
            <Link className="action" href="/markets">Explore markets <ArrowUpRight size={18}/></Link>
            <Link className="secondary" href="/social"><Radio size={16}/> Social feeds</Link>
          </div>
          <small>Free to try · No wallet required</small>
        </div>
        <Preview/>
      </div>
    </section>
    <div className="beta-container home-board"><Board home/>
      <section className="bottom-link">
        <div><h2>Can you spot a breakout?</h2>
          <p>Read seven days of real views, pick a direction and reveal what happened next.</p></div>
        <Link href="/replay" className="secondary">Replay challenge <ArrowRight size={17}/></Link>
      </section>
    </div>
  </main>;
}
