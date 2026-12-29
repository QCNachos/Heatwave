"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Radio, ArrowUpRight} from "lucide-react";
import {integer} from "@/lib/attention";

type Live = {login:string; name:string; viewers:number; at:number};

export function LiveStrip(){
  const [rows,setRows]=useState<Live[]>([]);
  useEffect(()=>{
    const ctrl=new AbortController();
    async function refresh(){
      if(document.hidden)return;
      try{
        const response=await fetch("/api/live",{cache:"no-store",signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(10000)])});
        if(!response.ok)throw Error();
        const data=await response.json();
        if(!ctrl.signal.aborted)setRows(data.live.filter((r:Live)=>/^[a-z0-9_]+$/.test(r.login)&&Number.isSafeInteger(r.viewers)
          && typeof r.name==="string" && data.asOf>=r.at && data.asOf-r.at<600).slice(0,4));
      }catch{if(!ctrl.signal.aborted)setRows([])}
    }
    void refresh();
    const timer=setInterval(refresh,60000);
    document.addEventListener("visibilitychange",refresh);
    return ()=>{ctrl.abort();clearInterval(timer);document.removeEventListener("visibilitychange",refresh)};
  },[]);
  if(!rows.length)return null;
  return <section className="live-strip" aria-label="Live on Twitch"><div className="beta-container">
    <span className="eyebrow"><Radio size={17}/> Twitch viewers</span>
    <div>{rows.map(r=><Link key={r.login} href={"/streams?channel="+r.login}>{r.name} <b>{integer(r.viewers)}</b></Link>)}</div>
    <Link className="see-all" href="/streams">All channels <ArrowUpRight size={15}/></Link>
  </div></section>;
}
