"use client";
import {useEffect,useState} from "react";
import rows from "../momentum/compare.json";

function Options({values,active,choose}:{values:string[],active:number,choose:(n:number)=>void}){
  return <div className="mo-tabs">{values.map((label,i)=>
    <button key={label} aria-pressed={active===i} onClick={()=>choose(i)}>{label}</button>)}</div>;
}
function percent(n:number|null){
  return n===null?"—":(n>0?"+":"")+(n/100).toFixed(2)+"%";
}
export function Comparison(){
  const [source,setSource]=useState(0);
  const [size,setSize]=useState(0);
  const [hold,setHold]=useState(0);
  const [sample,setSample]=useState(0);
  const sources=["Twitch","YouTube"];
  const row=rows.find(r=>r.source===sources[source]&&r.hold===(hold?6:1)
    &&r.floor===(sample===1?10:0)&&r.trim===Number(sample===2))!;
  const current=row.models[1];
  const long=(m:typeof current)=>percent(size?m.longBps:m.equalLongBps);
  const short=(m:typeof current)=>percent(size?m.shortBps:m.equalShortBps);
  return <div className="mo-card">
    <Options values={sources} active={source} choose={setSource}/>
    <Options values={["Same amount invested","One index unit"]} active={size} choose={setSize}/>
    <Options values={["1 hour","6 hours"]} active={hold} choose={setHold}/>
    <Options values={["All eligible","10+ activity per hour","Trim both ends"]} active={sample} choose={setSample}/>
    <div className="mo-stats" aria-live="polite">
      <div>V2 long<strong>{long(current)}</strong></div>
      <div>V2 short<strong>{short(current)}</strong></div>
      <div>Worst short trade<strong className="accent">{percent(current.worstShortBps)}</strong></div>
    </div>
    <p>{row.pairs.toLocaleString("en-US")} pairs across {row.runs.toLocaleString("en-US")} continuous runs. {size?"Each entry takes one index unit. Divide total profit by total entry value. Bigger creators carry more weight.":"Each entry gets the same starting value. This averages the individual percentage returns. Small denominators can create very large moves."}</p>
    <div className="mo-scroll"><table>
      <thead><tr>{["Method","Long wins","Short wins","Long return","Short return"].map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{row.models.map((m,i)=><tr key={m.key} className={i===1?"accent":""}>
        <td>{["Activity only","V2 · hourly bonus","V3 trial · net bonus"][i]}</td>
        <td>{m.long}</td><td>{m.short}</td><td>{long(m)}</td><td>{short(m)}</td></tr>)}</tbody>
    </table></div>
    <p>These paper returns are per trade, before margin limits. A −200% short loses twice its starting value. The replay assumes no liquidation, so losses can exceed the entire stake.</p>
    <details><summary>Check the data and formulas</summary>
      <p>Use the last three hours’ average activity per thousand. V2 adds each positive hour-to-hour increase to the activity before averaging. The V3 trial adds just the positive difference between the newest and oldest of four hours to the three-hour sum. It cancels repeated rises and falls. All three use identical entry times.</p>
      <p>For 10k → 20k → 10k → 20k, activity scores 16.67, V2 scores 23.33 and the trial scores 20. One-way increases give identical V2 and trial scores.</p>
      <p>We take consecutive non-overlapping holding periods in each run, skipping zero starting activity. The threshold uses average activity over the last three completed hours. Trimming drops the first and last price observation from every run before choosing trades. This changes which runs qualify.</p>
      <p>Archived YouTube net views and Twitch sampled chat arrivals are separate tests. A run ends at a data gap or the end of the recording. Several runs can belong to the same creator. The mark equals the index. Funding is zero and each side pays 0.025% on entry and exit. There is no slippage or compounding.</p>
    </details>
  </div>;
}

export function Weights(){
  const [weight,setWeight]=useState(60);
  const [ratio,setRatio]=useState(8);
  const share=100*weight*ratio/(weight*ratio+100-weight);
  return <div className="mo-card">
    <label>YouTube weight <b>{weight}%</b><input type="range" min="0" max="100" value={weight} onChange={e=>setWeight(+e.target.value)}/></label>
    <label>YouTube score relative to Twitch <b>{ratio}×</b><input type="range" min="0.25" max="20" step="0.25" value={ratio} onChange={e=>setRatio(+e.target.value)}/></label>
    <div style={{height:12,borderRadius:6,background:"#ad92ff",overflow:"hidden"}}><div style={{height:12,width:share+"%",background:"#ff854f"}}/></div>
    <p aria-live="polite">YouTube {share.toFixed(1)}% · Twitch {(100-share).toFixed(1)}%</p>
    <small>At this ratio a YouTube weight of {(100/(ratio+1)).toFixed(1)}% gives each platform half the points. This example illustrates sensitivity. Changing weights for each creator would break comparability.</small>
  </div>;
}

type Pair={name:string,login:string,channel:string,youtube:string,twitch:string,matched:boolean,end:number|null};
type Snapshot={creators:Pair[],asOf:number,enabled:boolean};
export function Coverage(){
  const [data,setData]=useState<Snapshot|null>(null);
  const [failed,setFailed]=useState(false);
  const [query,setQuery]=useState("");
  useEffect(()=>{
    const controller=new AbortController();
    async function load(){
      try{
        const res=await fetch("/api/cohort",{cache:"no-store",signal:controller.signal});
        if(!res.ok)throw Error();
        const value=await res.json();
        if(!Array.isArray(value.creators))throw Error();
        setData(value);setFailed(false);
      }catch{if(!controller.signal.aborted)setFailed(true)}
    }
    load();
    const timer=setInterval(load,60000);
    return ()=>{controller.abort();clearInterval(timer)};
  },[]);
  if(failed)return <p>Coverage unavailable. Retrying in one minute.</p>;
  if(!data)return <p>Checking the pilot…</p>;
  const pairs=data.creators.filter(p=>p.name.toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a,b)=>Number(b.matched)-Number(a.matched)||Number(b.twitch==="live")-Number(a.twitch==="live")||a.name.localeCompare(b.name));
  return <div className="mo-card">
    <div className="mo-stats">
      <div>Paired identities<strong>{data.creators.length}</strong></div>
      <div>Complete windows<strong>{data.creators.filter(p=>p.matched).length}</strong></div>
    </div>
    <small>{data.enabled?"Pilot enabled":"YouTube collection disabled"} · Checked {new Date(data.asOf*1000).toUTCString()}</small>
    <div className="mo-fields" style={{display:"block"}}><input type="search" aria-label="Find a creator" placeholder="Find a creator" value={query} onChange={e=>setQuery(e.target.value)}/></div>
    <div className="mo-scroll"><table>
      <thead><tr><th>Creator</th><th>YouTube ↗</th><th>Twitch ↗</th><th>Matched</th></tr></thead>
      <tbody>{pairs.map(p=><tr key={p.login}><td>{p.name}</td>
        <td><a href={"https://www.youtube.com/channel/"+p.channel}>{p.youtube}</a></td>
        <td><a href={"https://www.twitch.tv/"+p.login}>{p.twitch}</a></td>
        <td>{p.matched?"Yes":"—"}</td></tr>)}</tbody>
    </table></div>
    {!pairs.length&&<small>No matching creators.</small>}
  </div>;
}
