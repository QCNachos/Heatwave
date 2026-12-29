"use client";
import {useState} from "react";
import Link from "next/link";
import {integer} from "@/lib/attention";
import {clipMoves,parsePage,compare,maxSize,type Sample} from "@/lib/profile";
import observations from "@/lib/observations";
import handles from "@/lib/handles.json";
import annual from "@/lib/annual.json";
import type {SocialCreator} from "@/lib/social";

const signed=(v:number)=>(v>0?"+":"")+integer(v);
function Reading({sample:s,before}:{sample:Sample;before?:Sample}){
  const [hours,enter]=useState("");
  const movement=before?clipMoves(before,s,hours):null;
  const changes=movement?.rows??[];
  const sorted=[...s.clips].sort((a,b)=>
    (changes.find(v=>v.id===b.id)?.change??-Infinity)-(changes.find(v=>v.id===a.id)?.change??-Infinity));
  return <div className="profile-result">
    <h3>{s.platform} · @{s.handle}</h3>
    <div className="profile-counts">{Object.entries(s.metrics).map(([key,n])=>
      <div key={key}><small>{key}</small><strong>{integer(n)}</strong>
      {before?.metrics[key]!=null&&<small>Change {signed(n-before.metrics[key])}</small>}</div>)}</div>
    {movement&&before?.clips.length!==0&&<div className="clip-summary">
      <strong>{changes.length} matched · {movement.added} only in newer file · {movement.missing} missing from newer file</strong>
      {changes.length>0?<><label>Hours between captures
        <input type="text" inputMode="decimal" maxLength={8} placeholder="Optional" value={hours} onChange={e=>enter(e.target.value)}/>
      </label>
      <p>{hours&&!movement.perHour?"Enter 0.25 to 8,760 hours using a decimal point.":"Sorted by play change on matching videos. Rates use your time interval. Falling counts can reflect revisions."}</p></>:
        <p>No overlapping videos. No change can be calculated.</p>}
    </div>}
    {s.clips.length>0&&<details open={!!before}>
      <summary>{s.clips.length} sampled {s.clips.length===1?"video":"videos"} · play counts</summary>
      {sorted.map((v,i)=>{
        const diff=changes.find(x=>x.id===v.id);
        return <div className="video-row clip-row" key={v.id}>
          <a href={"https://www.tiktok.com/@"+s.handle+"/video/"+v.id} target="_blank" rel="noreferrer">{before?"…"+v.id.slice(-7):"Video "+(i+1)} ↗</a>
          <span>{integer(v.plays)}{diff?<small className={diff.change<0?"down":"up"}>{signed(diff.change)}
            {diff.rate!=null?" · ≈ "+integer(diff.rate)+"/h":""}</small>:before?<small>Newer file only</small>:null}</span>
        </div>
      })}
    </details>}
  </div>
}

export function Inspector(){
  const [files,set]=useState<Sample[]>([]);
  const [err,error]=useState(false);
  const [busy,working]=useState(false);
  async function load(f:File){
    working(true);
    try{
      if(f.size>maxSize)throw Error();
      const s=parsePage(await f.text());
      if(files[0])compare(files[0],s);
      set([...files,s]);error(false);
    }catch{error(true)}finally{working(false)}
  }
  return <section className="panel feed-box inspector" id="profiles">
    <div className="feed-head"><h2>Compare profile snapshots</h2><span className="symbol">Private · this tab</span></div>
    <p>Open authorized HTML source files from a TikTok creator embed, profile or video, an English Facebook Page or an Instagram profile embed. Choose the older file first, then a newer file for the same account. Up to 5 MB per file.</p>
    <p>Files stay in memory. We don’t execute the page or verify when it was saved. Counts can be rounded. Changes follow file order.</p>
    {files.length>0&&<Reading key={files.length} sample={files[files.length-1]} before={files.length===2?files[0]:undefined}/>}
    {err&&<p role="alert">Couldn’t match this file. Check its size, source format and account ID.</p>}
    <div className="profile-actions">
      {files.length<2&&<label className="snapshot-file">{files.length?"Compare newer file":"Open profile HTML"}
        <input aria-label="Profile HTML" type="file" accept=".html,.htm,.txt" disabled={busy} onChange={e=>{
          const f=e.target.files?.[0]; e.target.value=""; if(f)void load(f);
        }}/>
      </label>}
      {files.length===2&&<button onClick={()=>set([files[1]])}>Use latest as baseline</button>}
      {(files.length>0||err)&&<button disabled={busy} onClick={()=>{set([]);error(false)}}>Clear profiles</button>}
    </div>
  </section>
}

export function Major({creator:c}:{creator:SocialCreator}){
  const [show,toggle]=useState(false);
  const handle=handles[c.symbol as keyof typeof handles];
  return <section className="panel feed-box leading-platforms">
    <div className="feed-head"><h2>TikTok</h2><span className="symbol">@{handle}</span></div>
    <div className="profile-actions">
      <button onClick={()=>toggle(!show)}>{show?"Close TikTok":"Load TikTok profile"}</button>
      <a target="_blank" rel="noreferrer" href={"https://www.tiktok.com/@"+handle}>Open on TikTok ↗</a>
      {c.twitchLogin&&<Link href={"/streams?channel="+c.twitchLogin}>Twitch audience ↗</Link>}
    </div>
    <p>Loading connects to TikTok. Availability depends on the region and account. Use the direct link if the embed is blocked.</p>
    {show&&<iframe loading="lazy" title="TikTok creator profile" referrerPolicy="no-referrer" sandbox="allow-scripts allow-same-origin allow-popups" src={"https://www.tiktok.com/embed/@"+handle}/>}
    {c.symbol==="MRBEAST"&&<>
      <div className="source-line"><span>Historical sample · {observations.date} UTC</span><span>Fixed snapshot</span></div>
      {observations.samples.map(s=><Reading key={s.platform} sample={s}/>)}
      <p>TikTok plays are per video. Facebook reports people talking about this Page. Instagram reports account totals. These readings may be rounded and do not update automatically.</p>
    </>}
    <a href="#profiles">Compare TikTok, Facebook or Instagram files ↓</a>
  </section>
}

const likes=[["Bryce Adams",13124243],["lilianaheartsss",10388250],["PeachJars",9792535],["Ginny Potter",9577883],["Jenna Lynn Meowri",6954001],["Mistress Cardi",6798124]] as const;
export function Reports(){
  const [byViews,sort]=useState(false);
  const list=[...annual.rows].sort((a,b)=>byViews?b.views-a.views:a.rank-b.rank);
  return <details className="panel feed-box reports">
    <summary>Published rankings · OnlyFans &amp; Pornhub <span className="hint">18+ · statistics only</span></summary>
    <p>Historical research outside the practice markets. No live counters or private subscriber data.</p>
    <h3>OnlyFans · total likes</h3>
    <p>October 20, 2026 · Six highest in Ranking.bio’s sample of 49,345 active accounts. This independent ranking cannot establish views, subscribers or revenue.</p>
    {likes.map(([name,n],i)=><div className="video-row" key={name}><span>#{i+1} {name}</span><strong>{integer(n)}</strong></div>)}
    <a href="https://ranking.bio/en/guides/most-liked-onlyfans-creators" target="_blank" rel="noreferrer">Ranking.bio study ↗</a>
    <h3>Pornhub · search rank and reported views</h3>
    <p>{annual.date} · Six most searched performers in the annual report. View totals have no confirmed counting period. The # indicates search rank in either order.</p>
    <button className="more" onClick={()=>sort(!byViews)}>Sort by {byViews?"search rank":"reported views"}</button>
    {list.map(r=><div className="video-row" key={r.rank}><span>#{r.rank} {r.name}</span><strong>{integer(r.views)}</strong></div>)}
    <a href={annual.source} target="_blank" rel="noreferrer">Man of Many report ↗</a>
  </details>
}
