"use client";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowDownRight, ArrowUpRight, Radio, Twitch, ExternalLink, Search } from "lucide-react";
import {formatLevel,quote} from "@/lib/creatorIndex";
import { integer } from "@/lib/attention";
import { Avatar } from "@/components/Visuals";
import { audienceMove, eligible, horizon, makeCall, readCalls, resolveCall, validFeed,
  type Streams, type Channel, type Call, type Reading } from "@/lib/calls";

const key="heatwave.streamCalls.v1";
const clock=(s:number)=>new Date(s*1000).toISOString().slice(11,16);
const current=(c:Channel)=>c.status==="fresh" && c.history.at(-1)?.session!=null;
const labels = {won:"Correct",lost:"Miss",tie:"Tie",void:"Void"};
const checks = {close:"Counts agree",diverged:"Sources disagree",single:"One source",offline:"Offline"};

function Trail({points}:{points:Reading[]}) {
  if (points.length < 2) return <div className="trail-empty">First reading saved. The next check adds a trend point.</div>;
  const values=points.map(p=>p.viewers!);
  const high=Math.max(...values),low=Math.min(...values);
  const x=(i:number)=>10+(points[i].at-points[0].at)*580/(points.at(-1)!.at-points[0].at);
  const y=(v:number)=>high===low ? 60 : 104-88*(v-low)/(high-low);
  const line=values.map((v,i)=>x(i)+","+y(v)).join(" ");
  return <div className="view-trail">
    <svg viewBox="0 0 600 120" role="img" aria-label={points.length+" audience readings, low "+low+", high "+high}>
      <defs><linearGradient id="audience-fill" x2="0" y2="1"><stop stopColor="#ff814e" stopOpacity=".33"/><stop offset="1" stopColor="#ff814e" stopOpacity=".01"/></linearGradient></defs>
      {[16,60,104].map(v=><path key={v} d={"M0 "+v+"h600"} stroke="#ffffff15" strokeDasharray="5 6"/>)}
      <polygon points={"10,118 "+line+" 590,118"} fill="url(#audience-fill)"/>
      <polyline points={line} fill="none" stroke="#ff814e" strokeWidth={3} strokeLinejoin="round"/>
      {points.map((p,i)=><circle key={p.at} cx={x(i)} cy={y(p.viewers!)} r={4} fill={p.check==="close"?"#ffab77":"#aaa"}>
        <title>{clock(p.at)} UTC · {integer(p.viewers)}</title></circle>)}
    </svg>
    <div className="source-stamp"><span>{clock(points[0].at)} UTC</span><span>{points.length} samples</span><span>{clock(points.at(-1)!.at)} UTC</span></div>
  </div>;
}

function Focus({c,now,calls,pick,disabled}:{c:Channel;now:number;calls:Call[];pick:(s:Call["side"])=>void;disabled:boolean}) {
  const p=c.history.at(-1);
  const live=current(c);
  const baseline=c.history[0];
  const {change:move,score}=quote(c,now);
  const change=p?.followers!=null && baseline?.followers!=null && p.at>baseline.at ? p.followers-baseline.followers:null;
  const active=calls.find(r=>r.account===c.account&&!r.result);
  const allowed=eligible(c,now)&&!disabled;
  const points:Reading[]=[];
  for (const v of c.history.slice(-24).reverse()){
    if (!v.session || v.session!==p?.session || (points.length && points[0].at-v.at>480)) break;
    points.unshift(v);
  }
  return <section className="panel stream-focus">
    <div className="stream-name"><Avatar market={{symbol:c.symbol||c.login,name:c.name}} size={48}/>
      <div><h2>{c.name}</h2><a href={"https://www.twitch.tv/"+c.login} target="_blank" rel="noreferrer">@{c.login} <ExternalLink size={12}/></a></div>
      <span className={"data-state "+(live?"fresh":"")}>{c.status!=="fresh"?c.status:live?"Live":"Offline"}</span></div>
    <div className="audience-stats">
      <div><small>{c.status==="stale"?"Last viewers":"Concurrent viewers"}</small><strong>{integer(p?.viewers??null)}</strong>
        {move&&<small><b className={move.delta<0?"down":move.delta>0?"up":""}>{move.delta>0?"+":""}{integer(move.delta)}</b> in {Math.round(move.seconds/60)} min · from {integer(move.base)}</small>}</div>
      <div><small>Followers</small><strong>{integer(p?.followers??null)}</strong>
        {change!==null && p && <small><b className={change>0?"up":change<0?"down":"flat"}>{change>0?"+":""}{integer(change)}</b> over {Math.floor((p.at-baseline.at)/60)} min</small>}</div>
    </div>
    {score!==null&&<Link className="see-all" href={"/creator-index#channel-"+c.login}>Creator Index · {formatLevel(score)} · Check the math ↗</Link>}
    {live ? <Trail points={points}/> : <div className="trail-empty">{c.status==="fresh"?"This channel is offline. Pick a live channel to make a call.":"Waiting for a current reading. Calls are paused."}</div>}
    {p && <div className="source-stamp"><span>IVR · {clock(p.at)} UTC</span>
      {p.session && <span>DecAPI · {integer(p.secondary)} viewers</span>}<span>{checks[p.check]}</span></div>}
    <div className="call-box">
      {active ? <p role="status">You called <strong>{active.side}</strong> than {integer(active.base)} viewers. First eligible reading from {clock(active.at+horizon)} UTC decides it.</p> : <>
        <h3>More or fewer viewers in 15 minutes?</h3>
        <div className="call-buttons">{(["higher","lower"] as const).map(side=>
          <button key={side} disabled={!allowed} onClick={()=>pick(side)}>
            {side==="higher"?<><ArrowUpRight size={20}/> Higher</>:<><ArrowDownRight size={20}/> Lower</>}
          </button>)}</div>
        <p className="hint">{allowed?"Free practice · No credits at stake": "Calls need two recent, matching live readings and browser storage."}</p>
      </>}
    </div>
    {c.symbol && <Link href={"/social?creator="+c.symbol} className="see-all">More on {c.name} <ArrowUpRight size={15}/></Link>}
  </section>;
}

export default function StreamsBoard() {
  const desired=useSearchParams()?.get("channel");
  const [feed,setFeed]=useState<Streams>();
  const [selected,setSelected]=useState("");
  useEffect(()=>setSelected(""),[desired]);
  const [filter,setFilter]=useState("");
  const [sort,setSort]=useState<"Viewers"|"Followers"|"15m change">("Viewers");
  const [failure,setFailure]=useState(false);
  const [reload,setReload]=useState(0);
  const [calls,setCalls]=useState<Call[]>([]);
  const [error,setError]=useState("");
  const [received,setReceived]=useState(0);
  const [tick,setTick]=useState(0);
  useEffect(()=>{
    const ctrl=new AbortController();
    const refresh=()=>{if(!document.hidden)setReload(i=>i+1)};
    const timer=setInterval(refresh,30000);
    const time=setInterval(()=>setTick(Date.now()),5000);
    document.addEventListener("visibilitychange",refresh);
    async function run(){
      try{
        const res=await fetch("/api/streams",{cache:"no-store",signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(12000)])});
        if(!res.ok)throw Error();
        const d:Streams=await res.json();
        if(!validFeed(d))throw Error();
        if(ctrl.signal.aborted)return;
        const now=Date.now();
        setTick(now);setReceived(now);setFeed(d);setFailure(false);
        // Pin the first live channel so changes in rank cannot change a pending choice.
        const first=d.channels.filter(current).sort((a,b)=>b.history.at(-1)!.viewers!-a.history.at(-1)!.viewers!)[0];
        if(first && !desired)setSelected(prev=>prev || first.login);
      }catch{if(!ctrl.signal.aborted){setFailure(true);setFeed(undefined)}}
    }
    void run();
    return ()=>{ctrl.abort();clearInterval(timer);clearInterval(time);document.removeEventListener("visibilitychange",refresh)};
  },[reload,desired]);
  useEffect(()=>{
    if(!feed)return;
    function sync(){
      try{
        const raw=localStorage.getItem(key);
        const updated=readCalls(raw).map(c=>resolveCall(c,feed!));
        if(raw && raw!==JSON.stringify(updated))localStorage.setItem(key,JSON.stringify(updated));
        setCalls(updated);setError("");
      }catch{setError("Call history is unavailable. Check this browser’s storage or clear your call history.")}
    }
    sync();window.addEventListener("storage",sync);
    return ()=>window.removeEventListener("storage",sync);
  },[feed]);
  if(!feed)return failure?<p className="warning" role="alert">Streams unavailable. <button onClick={()=>setReload(i=>i+1)}>Retry</button></p>:<p role="status">Checking Twitch channels…</p>;
  const now=feed.asOf+Math.floor((tick-received)/1000);
  const rank=(c:Channel)=>current(c)?2:c.status==="fresh"?1:0;
  const byAudience=(a:Channel,b:Channel)=>(b.history.at(-1)?.followers??-1)-(a.history.at(-1)?.followers??-1);
  const moves=new Map(feed.channels.map(c=>[c.login,audienceMove(c,now)]));
  const delta=(c:Channel)=>moves.get(c.login)?.delta;
  const sorted=[...feed.channels].sort((a,b)=>sort==="15m change"?
    (delta(b)??-Infinity)-(delta(a)??-Infinity)||rank(b)-rank(a)||byAudience(a,b):sort==="Followers"?
    Number(b.status==="fresh")-Number(a.status==="fresh")||byAudience(a,b):rank(b)-rank(a)||
    (b.history.at(-1)?.viewers??0)-(a.history.at(-1)?.viewers??0)||
    (b.history.at(-1)?.followers??0)-(a.history.at(-1)?.followers??0));
  const chosen=sorted.find(c=>c.login===(selected||desired))||sorted[0];
  const visible=sorted.filter(c=>(c.name+" "+c.login).toLowerCase().includes(filter.toLowerCase().trim()));
  function pick(side:Call["side"]){
    try{
      const at=feed!.asOf+Math.floor((Date.now()-received)/1000);
      if(document.hidden || Date.now()-received>60000 || !eligible(chosen,at)){setReload(i=>i+1);return}
      const saved=readCalls(localStorage.getItem(key));
      if(saved.some(c=>!c.result&&c.account===chosen.account)){setReload(i=>i+1);return}
      const next=[makeCall(chosen,side,at),...saved].slice(0,100);
      localStorage.setItem(key,JSON.stringify(next));setCalls(next);
    }catch{setError("Couldn’t save your call in this browser.")}
  }
  const live=sorted.filter(current);
  const graded=calls.filter(c=>c.result==="won"||c.result==="lost");
  return <>
    <div className="eyebrow"><Twitch size={16}/> Twitch · Practice</div>
    <h1>Live audiences</h1>
    <p className="stream-intro">Follow {sorted.length} channels and predict the next move in viewer counts. Readings refresh about every five minutes.</p>
    <div className="stream-grid">
      <aside className="panel channel-picker">
        <div className="stream-name"><Radio className="accent" size={19}/><strong>{live.length} live</strong>
          <span className="hint">{sorted.filter(c=>c.status==="fresh").length} of {sorted.length} current</span></div>
        <label className="search"><Search size={16}/><input type="search" aria-label="Find a channel" value={filter} onChange={e=>setFilter(e.target.value)} placeholder="Find a channel"/></label>
        <div className="tabs">{(["Viewers","Followers","15m change"] as const).map(s=>
          <button key={s} aria-pressed={sort===s} onClick={()=>setSort(s)}>{s}</button>)}</div>
        {sort==="15m change"&&<p className="movement-note hint">Net viewer change · {sorted.filter(c=>delta(c)!=null).length} qualify. A dash means insufficient matching readings.</p>}
        <div className="channel-list">{visible.map(c=><button type="button" key={c.login} aria-pressed={c.login===chosen.login} onClick={()=>setSelected(c.login)}>
          <Avatar market={{symbol:c.symbol||c.login,name:c.name}} size={29}/>{c.name}
          {sort==="15m change"?<span className={delta(c)==null?"hint":delta(c)!>0?"up":delta(c)!<0?"down":"hint"}>
            {delta(c)!>0?"+":""}{integer(delta(c)??null)}</span>:<span className={current(c)?"up":"hint"}>{sort==="Followers"&&c.status==="fresh"?integer(c.history.at(-1)?.followers??null):current(c)?integer(c.history.at(-1)!.viewers):c.status==="fresh"?"Offline":c.status}</span>}
        </button>)}{!visible.length&&<p className="hint">No matching channel.</p>}</div>
      </aside>
      <div>
        <Focus c={chosen} now={now} calls={calls} disabled={!!error||tick-received>60000} pick={pick}/>
        {error&&<p role="alert" className="warning">{error}</p>}
        <section className="panel call-history"><div className="stream-name"><h2>Your calls</h2><span className="hint">{graded.length?calls.filter(c=>c.result==="won").length+" / "+graded.length+" correct":"No scored calls yet"}</span></div>
          {!calls.length&&<p className="hint">Your last 100 predictions stay in this browser.</p>}
          {calls.map(c=><div className="saved-call" key={c.at+c.login}>
            <button onClick={()=>setSelected(c.login)}>@{c.login}</button><span>{clock(c.at)} UTC · {c.side}</span>
            <span>{integer(c.base)} → {integer(c.final??null)}</span>
            <b className={c.result==="won"?"up":c.result==="lost"?"down":"hint"}>{c.result?labels[c.result]:"Pending"}</b>
          </div>)}
          {(calls.length>0||error)&&<button className="hint" onClick={()=>{
            if(!window.confirm("Clear all predictions and results from this browser?"))return;
            try{localStorage.removeItem(key);setCalls([]);setError("")}catch{setError("Browser storage is unavailable.")}
          }}>Clear call history</button>}
        </section>
        <Link href="/credits#coverage" className="see-all">Check feed coverage <ArrowUpRight size={14}/></Link>
        <details className="stream-rules"><summary>Sources and scoring</summary>
          <p>IVR reports the channel, followers and audience. DecAPI checks concurrent viewers. Both are third-party services and can share upstream data or lag. We accept a difference of up to 15% of the IVR count or 20 viewers, whichever is larger.</p>
          <p>15m change ranks the net change in concurrent IVR viewers over roughly 15 minutes (±90 seconds). We require an uninterrupted stream, matching readings and the same direction from both sources. This measures concurrent audience size. It cannot count individual arrivals.</p>
          <p>We compare the displayed IVR count to the first sample at or after 15 minutes, allowing seven minutes for the next check. A tie earns no score. A stream change, missing history, disagreement or gap over eight minutes voids the call. Revisit within 24 hours to record the result. Practice balances are unaffected.</p>
        </details>
      </div>
    </div>
  </>;
}
