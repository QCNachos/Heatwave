import Link from "next/link";
import Market from "./Desk";
import results from "./results.json";
import "../momentum/lab.css";
import "./desk.css";

export const metadata={title:"Heatwave V4 · Paper market"};
const real=results.report.filter(r=>r.source!=="Synthetic");
const pct=(x:number)=>(100*x).toFixed(1)+"%";
export default function Page(){
  return <main className="beta-container mo v4">
    <div className="eyebrow">Creator Index V4 · Paper market</div>
    <h1>Trade the breakout</h1>
    <p>Pick a side, then play the next hour. Your order moves the market price. Only the audience moves the index.</p>
    <Market/>
    <section>
      <div className="eyebrow">01 / The calculation</div>
      <h2>Count this hour. Add the growth bonus.</h2>
      <p>For the Clavicular illustration, multiply YouTube views by 60% and Twitch viewer-hours by 40%, then add them. Those weights are experimental. The historical examples use one platform at a time.</p>
      <p>One point per 1,000 activity units. Add one quarter of the increase over two hours ago, if positive. Keep a floor equal to the larger of a quarter of this hour’s activity points or 90% of the previous floor. Use whichever is higher, the score or the floor.</p>
      <p>After steady 10k hours, a jump to 40k gives 40 + 30 ÷ 4 = <b>47.5</b>. Hold at 40k and the next scores are <b>47.5 → 40</b>. If the count then falls to zero the floor gives <b>9 → 8.1</b>. Missing readings end a run. A confirmed zero is a reading.</p>
      <details><summary>Market price, fills and funding</summary>
        <p>Background orders set a simulated premium between −8% and +8%. Each $100 long adds 0.5 percentage points. Each $100 short removes the same amount. Orders fill halfway between the prices before and after your order. Closing removes its effect.</p>
        <p>The hourly funding rate is the opening premium divided by eight, limited to ±0.5%. Positive means longs pay. Multiply the opening market price by your units and the rate. The vault takes the other side. Each fill costs 0.025% of its value.</p>
        <p>You and the vault each lock the stake. Net gains and losses stop at that stake, including funding and fees. Hitting either limit closes the trade at the hourly check. Otherwise you can exit early or hold until 21 days or the end of the tape. New entries pause when the floor alone sets the index.</p>
      </details>
    </section>
    <section>
      <div className="eyebrow">02 / Historical test</div>
      <h2>How quickly does the index turn?</h2>
      <p>When hourly activity reversed direction, we checked whether the index moved with it in that same hour. This measures responsiveness. It does not predict the next hour.</p>
      <div className="mo-scroll"><table><thead><tr>{["Archive","Reversals","V3 trial","V4","Movement vs V3"].map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{real.map(r=><tr key={r.source}><td>{r.source}</td><td>{r.reversals}</td><td>{pct(r.stats[0].turn/r.reversals)}</td><td>{pct(r.stats[1].turn/r.reversals)}</td><td>{(r.stats[1].move/r.stats[0].move).toFixed(2)}×</td></tr>)}</tbody>
      </table></div>
      <p>Movement sums absolute point changes in hours when activity changed. Twitch measures sampled chat arrivals. YouTube measures net views on fixed sets of videos. Each archive runs separately.</p>
      <details><summary>Why the entry rule matters</summary>
        <p>Each eligible hour starts an independent $100 position per side against the vault. Background demand is zero. Compare average net dollars per trade with and without the pause at the floor. No slippage beyond the simulated order impact. These are historical scenarios with complete observations.</p>
        <div className="mo-scroll"><table><thead><tr>{["Source","At floor","Pairs","Long net","Short net","Short loss caps"].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>
          {real.flatMap(r=>["active","open"].map(policy=>{
            const [l,s]=r.trades.filter(t=>t.policy===policy);
            return <tr key={r.source+policy}><td>{r.source}</td><td>{policy==="active"?"Pause":"Allow"}</td><td>{s.orders}</td><td>{(l.net/l.orders).toFixed(2)}</td><td>{(s.net/s.orders).toFixed(2)}</td><td>{s.lossCaps}</td></tr>;
          }))}
        </tbody></table></div>
        <p>Entry selection changes the sample and can reverse the result. The pilot uses one position at a time. A capped payout protects that ticket, while a series of winning traders could still deplete the vault.</p>
      </details>
      <p><Link href="/research">Compare V3 and platform coverage →</Link> · <Link href="/momentum">Try the V2 calculator →</Link></p>
    </section>
  </main>;
}
