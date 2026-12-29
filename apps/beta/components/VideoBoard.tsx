"use client";
import Link from "next/link";
import {useSocial} from "@/lib/social";
import {integer,day} from "@/lib/attention";
import {Avatar} from "./Visuals";
export default function VideoBoard(){
  const {data,failed,retry}=useSocial();
  const channels=data?.creators.filter(c=>c.youtube.status==="fresh"&&c.youtube.videos[0]?.views!=null)
    .sort((a,b)=>b.youtube.videos[0].publishedAt.localeCompare(a.youtube.videos[0].publishedAt))??[];
  const selected=channels.slice(0,5);
  return <section className="beta-container home-videos">
    <div className="ix-line"><h2>Latest on YouTube</h2><Link className="see-all" href="/social?platform=youtube">Video history ↗</Link></div>
    <p className="hint">Cumulative views on the newest sampled upload per channel. These counts stay separate from the Heatwave index.</p>
    {failed?<p role="alert">Video feed unavailable. <button className="accent" onClick={retry}>Retry</button></p>:!data?<p>Checking uploads…</p>:!selected.length?
      <p className="hint">No current video counters. <Link className="accent" href="/credits#coverage">See coverage</Link></p>:
      selected.map(c=>{
        const v=c.youtube.videos[0];
        return <Link className="home-upload" href={"/social?platform=youtube&creator="+c.symbol} key={c.symbol}>
          <Avatar market={c}/><strong>{c.name}</strong><span>{v.title}</span><small>{day(v.publishedAt)}</small>
          <b>{integer(v.views)} views</b>
        </Link>
      })}
  </section>
}
