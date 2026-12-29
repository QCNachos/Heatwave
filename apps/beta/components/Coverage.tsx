"use client";
import {useState,useEffect} from "react";
import Link from "next/link";

type Source = {name:string; total:number; fresh:number; stale:number; disabled:boolean;
  label:string; active:number|null; oldestCurrent:string|null};
type Report = {asOf:string; sources:Source[]};
const stamp=(s:string)=>new Date(s).toISOString().slice(5,16).replace("T"," ")+" UTC";

export default function Coverage(){
  const [report,setReport]=useState<Report>();
  const [failed,setFailed]=useState(false);
  const [attempt,bump]=useState(0);
  useEffect(()=>{
    const ctrl=new AbortController();
    const refresh=()=>{if(!document.hidden)bump(n=>n+1)};
    const timer=setInterval(refresh,60000);
    document.addEventListener("visibilitychange",refresh);
    async function get(){
      try{
        const r=await fetch("/api/coverage",{cache:"no-store",signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(10000)])});
        if(!r.ok)throw Error();
        const d:Report=await r.json();
        if(!d.sources?.length||!Number.isFinite(Date.parse(d.asOf))||d.sources.some(s=>!s.total||
          s.fresh>s.total||(s.oldestCurrent&&!Number.isFinite(Date.parse(s.oldestCurrent)))))throw Error();
        if(!ctrl.signal.aborted){setReport(d);setFailed(false)}
      }catch{if(!ctrl.signal.aborted){setReport(undefined);setFailed(true)}}
    }
    void get();
    return ()=>{ctrl.abort();clearInterval(timer);document.removeEventListener("visibilitychange",refresh)};
  },[attempt]);
  return <section id="coverage">
    <h2>Feed coverage</h2>
    <p>Current readings show how many profiles passed each source’s checks. Activity counts only those with observed matches. A dash means we don’t have a current sample.</p>
    {failed?<div className="warning" role="alert">Coverage unavailable. <button onClick={()=>bump(n=>n+1)}>Retry</button></div>:
      !report?<span role="status">Checking sources…</span>:<>
        <div className="coverage-table">
          <div><span>Source</span><span>Current</span><span>Activity</span><span>Oldest current</span></div>
          {report.sources.map(s=><div key={s.name}>
            <Link href={s.name==="Twitch"?"/streams":s.name==="Wikipedia"?"/markets":"/social"}>{s.name}</Link>
            <span className={s.disabled?"hint":s.fresh===s.total?"up":"accent"}>{s.disabled?"Off":s.fresh+" / "+s.total}</span>
            <span>{s.active===null?"—":s.active+" "+s.label}</span>
            <span>{s.oldestCurrent?stamp(s.oldestCurrent):"—"}</span>
          </div>)}
        </div>
        <div className="hint">Checked {stamp(report.asOf)} · Includes only mapped channels. Upstream data can lag.</div>
      </>}
  </section>;
}
