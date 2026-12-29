"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {ArrowUpRight, Radio} from "lucide-react";
import {validFeed,type Streams} from "@/lib/calls";
import {quote,formatLevel} from "@/lib/creatorIndex";
import {integer} from "@/lib/attention";
import {Avatar} from "./Visuals";
import "./indexBoard.css";

const time=(t:number)=>new Date(t*1000).toISOString().slice(11,19);
type Row=ReturnType<typeof quote>;
function Receipt({row:r}:{row:Row}){
  const {channel:c,p,change:m,score}=r;
  return <div className="ix-receipt">
    {score!==null&&m&&p?<><p>{integer(p.viewers)} ÷ {integer(m.base)} × 100 = <b>{formatLevel(score)}</b></p>
      <small>IVR · {time(m.from)} → {time(p.at)} UTC · checked with DecAPI</small></>:
      <p>{r.reason}. We need two matching sources throughout one 15-minute window.</p>}
    <div className="ix-links"><a href={"https://www.twitch.tv/"+c.login} target="_blank" rel="noreferrer">Open Twitch ↗</a>
    <Link href={"/streams?channel="+c.login}>View history &amp; call ↗</Link></div>
  </div>;
}

export function IndexBoard({home=false}:{home?:boolean}){
  const [feed,setFeed]=useState<Streams>();
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    if(home||!feed||!location.hash.startsWith("#channel-"))return;
    const el=document.getElementById(location.hash.slice(1));
    if(el instanceof HTMLDetailsElement&&!el.dataset.visited){
      el.open=true;el.dataset.visited="true";el.scrollIntoView({block:"center"});
    }
  },[home,feed]);
  const [attempt,refresh]=useState(0);
  const [clock,setClock]=useState(0);
  const [received,receivedAt]=useState(0);
  useEffect(()=>{
    const ctrl=new AbortController();
    const reload=()=>{if(!document.hidden)refresh(x=>x+1)};
    const timer=setInterval(reload,30000);
    const tick=setInterval(()=>setClock(Date.now()),5000);
    document.addEventListener("visibilitychange",reload);
    async function get(){
      try{
        const response=await fetch("/api/streams",{cache:"no-store",signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(12000)])});
        if(!response.ok)throw Error();
        const next:Streams=await response.json();
        if(!validFeed(next))throw Error();
        if(ctrl.signal.aborted)return;
        const stamp=Date.now();
        receivedAt(stamp);setClock(stamp);setFeed(next);setFailed(false);
      }catch{if(!ctrl.signal.aborted){setFeed(undefined);setFailed(true)}}
    }
    void get();
    return ()=>{ctrl.abort();clearInterval(timer);clearInterval(tick);document.removeEventListener("visibilitychange",reload)};
  },[attempt]);
  const now=(feed?.asOf??0)+Math.max(0,Math.floor((clock-received)/1000));
  const rows=feed?.channels.filter(c=>c.history.at(-1)?.session&&c.status==="fresh"&&now-c.history.at(-1)!.at<600)
    .map(c=>quote(c,now)).sort((a,b)=>(b.score??-1)-(a.score??-1)||(b.p?.viewers??0)-(a.p?.viewers??0))??[];
  const qualified=rows.filter(r=>r.score!==null).length;
  const first=rows[0];
  return <section className={"ix-board panel "+(home?"ix-home":"")} id="live-index">
    <div className="ix-line"><span className="eyebrow"><Radio size={16}/> Twitch · 15 min</span><small>{feed?qualified+" of "+rows.length+" live scored":"Creator Index"}</small></div>
    {home&&first&&<div className="ix-feature">
      <div className="ix-line"><h2>{first.channel.name}</h2><span className="symbol">{first.score===null?"Viewers":"Index"}</span></div>
      <strong>{first.score===null?integer(first.p!.viewers):formatLevel(first.score)}</strong>
      {first.score===null?<p className="hint">{first.reason} · index pending</p>:
        <p className="hint">{integer(first.change!.base)} → {integer(first.p!.viewers)} viewers</p>}
    </div>}
    {!home&&<h2>Live readings</h2>}
    {failed?<p role="alert">Feed unavailable. <button className="accent" onClick={()=>refresh(x=>x+1)}>Retry</button></p>:
      !feed?<p role="status">Checking Twitch channels…</p>:!rows.length?<p>No current live readings. Check <Link className="accent" href="/credits#coverage">source coverage</Link>.</p>:<>
      <div className="ix-row ix-cols"><span>Channel</span><span>Start</span><span>Now</span><span>Index</span></div>
      {rows.slice(0,home?4:undefined).map(r=><details id={"channel-"+r.channel.login} key={r.channel.account}>
        <summary className="ix-row">
          <span><Avatar market={{symbol:r.channel.symbol||r.channel.login,name:r.channel.name}} size={24}/>{r.channel.name}</span>
          <span>{integer(r.change?.base??null)}</span><span>{integer(r.p!.viewers)}</span>
          <b className={r.score===null?"hint":r.score>100?"up":r.score<100?"down":""}>{r.score===null?"—":formatLevel(r.score)}</b>
        </summary>
        <Receipt row={r}/>
      </details>)}
      <small>Open a row to check the math. A dash means no valid comparison.</small>
    </>}
    <Link className="see-all" href={home?"/creator-index":"/streams"}>{home?"How the index works":"All Twitch channels"} <ArrowUpRight size={16}/></Link>
  </section>;
}
