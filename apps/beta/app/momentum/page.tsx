import Link from "next/link";
import {Calculator,Replay} from "./Lab";
import rows from "./replay.json";
import "./lab.css";

export const metadata={title:"Momentum · Creator Index V2"};
export default function MomentumPage(){
  return <main className="beta-container mo">
    <div className="eyebrow">Creator Index V2 · Paper lab</div>
    <h1>When does the wave turn?</h1>
    <p>Follow hourly activity and the extra points a creator earns when it speeds up. Compare the index with a simulated market price and see who pays funding.</p>
    <Link href="/research">V3 research · Compare short returns and platform coverage →</Link>
    <Replay/>
    <section>
      <div className="eyebrow">01 / Check the math</div>
      <h2>Count the activity. Add the increase.</h2>
      <p>For each hour, give a creator credit for new views plus any increase over the previous hour. Average the last three results and divide by 1,000. Do that for each platform, then multiply by the weights and add.</p>
      <p>Four hours of 10k, 20k, 30k and 40k views give scores of 30k, 40k and 50k. The average is <b>40 points</b>. If views then hold at 45k per hour, the index moves through <b>46.67 → 48.33 → 46.67 → 45</b>. The bonus expires even as lifetime views keep climbing.</p>
      <Calculator/>
      <p>Use the same basket, units, weights and UTC hours for every creator you compare. A steady 100k views per hour scores ten times a steady 10k on the same platform. A smaller creator can briefly overtake a bigger one during a surge.</p>
      <p>These trial weights express a preference for YouTube reach. Input volume also affects each platform’s actual share. Comparing views with live viewer-hours is an assumption. We need matched creator data to calibrate that conversion. Sentiment and follower counts have no vote here.</p>
    </section>
    <section>
      <div className="eyebrow">02 / Historical check</div>
      <h2>Both sides of every window</h2>
      <p>One long and one short entered at the same simulated price. Here the mark equals the index and funding is zero. Both pay fees, so both can lose. The last column counts correct profitable calls if you went long on faster activity and short on slower activity, skipping ties.</p>
      <div className="mo-scroll"><table><thead><tr>{["Source","Hold","Pairs","Zero starts skipped","Long wins","Short wins","Follow the change"].map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.filter(r=>!r.pressure && r.source!=="Synthetic").map(r=><tr key={r.source+r.hold}><td>{r.source}</td><td>{r.hold}h</td><td>{r.pairs}</td><td>{r.paused}</td><td>{r.longWins}</td><td>{r.shortWins}</td><td>{r.signalWins} / {r.signals}</td></tr>)}</tbody>
      </table></div>
      <p><a href="https://github.com/quanghieu2608/youtube-views-tracker/tree/3007464f46b45aa78c5a3a105fd5dd9caca3e57a">YouTube archive ↗</a> · Dec 27–29, 2026. Net hourly changes for fixed sets of tracked videos. Corrections can offset views. <a href="https://cseweb.ucsd.edu/~jmcauley/datasets.html#twitch">UC San Diego Twitch sample ↗</a> · Hourly chat session starts in the 100k sample, a proxy for arrivals. Each archive runs alone at 100% weight.</p>
      <p>Windows overlap and require complete observations. Quiet periods, gaps and short broadcasts limit coverage. No actual exchange fills, leverage or liquidation. These counts test the mechanics and cannot establish profitability.</p>
      <Link href="/creator-index">See the live 15-minute Twitch comparison →</Link>
    </section>
  </main>;
}
