"use client";
import {useState} from "react";
import {funding,gains,momentum,quote,settle} from "@/lib/momentum";
import rows from "./replay.json";

const display=(v:number,d=3)=>v.toLocaleString("en-US",{maximumFractionDigits:d,minimumFractionDigits:d});
const samples=[
  {name:"Clavicular · scenario",unit:"Illustrative views",data:[10,10,10,10,20,30,40,45,45,45,45,40,30].map(v=>v*1000)},
  ...rows.filter(r=>r.sample).map(r=>({name:r.source+" · archive",unit:r.source==="Twitch"?"Sampled chat arrivals":"Net video views",data:r.sample!}))
];

export function Replay(){
  const [source,choose]=useState(0);
  const [start,enter]=useState(3);
  const [hold,duration]=useState(3);
  const [pressure,demand]=useState(40);
  const [exitPressure,exitDemand]=useState(0);
  const {data,unit}=samples[source];
  const end=start+hold;
  const path=data.slice(3).map((_,i)=>{
    const value=momentum([{weight:100,hours:data.slice(i,i+4)}])!.index;
    return quote(value,pressure+(exitPressure-pressure)*Math.max(0,Math.min(1,(i-start)/hold)));
  });
  const open=path[start], close=path[end];
  const rate=funding(open);
  const max=Math.max(...path.map(q=>Math.max(q.mark,q.index)))*1.1;
  const line=(key:"mark"|"index")=>path.map((q,i)=>i*60+","+(170-160*q[key]/max)).join(" ");
  return <div className="mo-card">
    <div className="mo-tabs">{samples.map((s,i)=><button key={s.name} aria-pressed={source===i} onClick={()=>choose(i)}>{s.name}</button>)}</div>
    <div className="mo-grid"><div>
      <div className="mo-stats">
        <div>Index at entry<strong className="accent">{display(open.index,4)}</strong></div>
        <div>Market price<strong>{display(open.mark,4)}</strong></div>
        <div>First hour<strong>{display(rate*100,3)}%</strong></div>
      </div>
      <svg viewBox="-12 0 564 193" role="img" aria-label="Orange index and white paper price. Highlight shows the holding period.">
        {[10,50,90,130,170].map(y=><path key={y} d={"M0 "+y+"h540"} stroke="#ffffff14"/>)}
        <rect x={start*60} width={hold*60} height="170" fill="#ff804717"/>
        <polyline points={line("index")} stroke="#ff844b" strokeWidth="4" fill="none"/>
        <polyline points={line("mark")} stroke="white" strokeDasharray="5 5" strokeWidth="1.7" fill="none"/>
        {path.map((q,i)=><g key={i}><circle cx={60*i} cy={170-160*q.mark/max} r={i===start||i===end?5:2} fill="white"/>
          <text x={60*i} y="189" fontSize="12" textAnchor="middle" fill="#ccc">H{i+4}</text></g>)}
      </svg>
      <small>{unit} · {data.slice(start,start+4).join(" → ")} at entry<br/>H{end+4} exit · Index {display(close.index,4)} · Market {display(close.mark,4)}</small>
      <details><summary>Show hourly receipts</summary><div className="mo-scroll"><table>
        <thead><tr>{["Hour","Activity","Change","Index","Market","Funding"].map(t=><th key={t}>{t}</th>)}</tr></thead>
        <tbody>{path.map((q,i)=><tr key={i}><td>H{i+4}</td><td>{data[i+3]}</td><td>{data[i+3]-data[i+2]}</td><td>{display(q.index,5)}</td><td>{display(q.mark,5)}</td><td>{display(funding(q)*100)}%</td></tr>)}</tbody>
      </table></div></details>
    </div><div>
      {[
        {label:"Entry hour",value:start+4,min:4,max:12,slide:(v:number)=>{enter(v-4);duration(Math.min(hold,13-v))}},
        {label:"Hours held",value:hold,min:1,max:Math.min(6,9-start),slide:duration},
        {label:"Entry pressure",value:pressure,min:-100,max:100,slide:demand},
        {label:"Exit pressure",value:exitPressure,min:-100,max:100,slide:exitDemand}
      ].map(x=><label key={x.label}>{x.label}<b>{x.value}{x.min<0?"%":""}</b><input aria-label={x.label} type="range" min={x.min} max={x.max} value={x.value} onChange={e=>x.slide(+e.target.value)}/></label>)}
      <small>{rate>0?"Longs pay shorts":rate<0?"Shorts pay longs":"No funding"} in the first hour.</small>
    </div></div>
    <div className="mo-scroll"><table><thead><tr>{["One unit","Price move","Funding","Fees","Net points"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{([1,-1] as const).map(side=>{
        const p=settle(path.slice(start,end+1),side);
        return <tr key={side}><td>{side===1?"Long":"Short"}</td>{[p.move,p.carry,-p.fees,p.net].map((v,i)=><td key={i} style={{color:i===3?(v>0?"#65e4ba":"#ff997c"):undefined}}>{display(v,6)}</td>)}</tr>;
      })}</tbody></table></div>
    <details><summary>How price and funding work</summary>
      <p>Pressure is simulated net long demand as a percentage of total positions. Divide it by 20 for the premium. At +40% pressure a 100 index trades at 102. Pressure moves evenly between your settings and stays fixed outside the trade.</p>
      <p>Hourly funding = (market ÷ index − 1) ÷ 8, capped at ±0.5%. At 102, longs pay shorts 0.25% of 102, or 0.255 points. Below the index, shorts pay. Use each hour’s opening price. Both sides pay 0.025% at entry and exit. Paper positions expire within six hours.</p>
    </details>
  </div>;
}

const names=["YouTube","Twitch","Pornhub"];
const initial=[[100000,110000,130000,160000,200000],[5000,5000,5000,5000],[20000,22000,24000,26000,28000]].map(a=>a.map(String));
const parse=(s:string)=>/^\d+$/.test(s)?Number(s):NaN;
export function Calculator(){
  const [weights,setWeights]=useState(["60","40","0"]);
  const [values,setValues]=useState(initial);
  const inputs=values.map((v,i)=>({weight:parse(weights[i]),hours:i===1?v.map(parse):gains(v.map(parse))??[]}));
  const result=momentum(inputs);
  return <div className="mo-card">
    <div className="mo-tabs">{[["60","40","0"],["60","35","5"],["100","0","0"]].map(w=>
      <button key={w.join()} aria-pressed={weights.join()===w.join()} onClick={()=>setWeights(w)}>{w.join(" / ")}</button>)}
      <button onClick={()=>{setWeights(["60","40","0"]);setValues(initial)}}>Reset</button></div>
    <p>Separate example · Enter five consecutive hourly counter readings for video views, oldest first. For Twitch, enter four hourly averages of concurrent viewers, one viewer-hour per average viewer. Use a fixed list of videos.</p>
    {inputs.map(({weight,hours},i)=>{
      const part=weight?momentum([{weight:100,hours}])?.parts[0]:null;
      const points=part?part.score*weight/100:0;
      return <div className="mo-row" key={names[i]}>
        <div className="mo-fields"><b>{names[i]}</b><label>Weight %<input inputMode="numeric" aria-label={names[i]+" weight"} value={weights[i]} onChange={e=>setWeights(weights.map((w,j)=>i===j?e.target.value:w))}/></label>
          {values[i].map((v,j)=><label key={j}>{i===1?"Avg ":"Total "}{j+1}<input disabled={weight===0} aria-label={names[i]+" reading "+(j+1)} inputMode="numeric" value={v} onChange={e=>setValues(values.map((row,k)=>i===k?row.map((x,l)=>j===l?e.target.value:x):row))}/></label>)}
        </div>
        {part&&result?<small>{hours.join(" → ")} · Last change {part.change>0?"+":""}{part.change}<br/>({display(part.level)} base + {display(part.lift)} bonus) × {weight}% = <b>{display(points)} points</b> {result.index>0?"("+display(100*points/result.index,1)+"% of index)":""}</small>:weight===0?<small>Excluded</small>:null}
      </div>;
    })}
    <div aria-live="polite" className="accent">{result?"Index · "+display(result.index,5):"Check whole weights totaling 100% and fill all active readings. Video totals must never decrease."}</div>
    <small>Missing data pauses the calculation. A confirmed zero counts. No automatic redistribution. All inputs are hypothetical, including the optional Pornhub example.</small>
  </div>;
}
