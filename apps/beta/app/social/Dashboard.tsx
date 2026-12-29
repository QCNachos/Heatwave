"use client";
import { useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowUpRight, ExternalLink, Radio, Search, UsersRound, Hash, TvMinimalPlay } from "lucide-react";
import { day, integer } from "@/lib/attention";
import { names, type Provider, signalTitle, uses, useSocial, type SocialCreator } from "@/lib/social";
import { Avatar } from "@/components/Visuals";
import {Major,Inspector,Reports} from "./Major";
import handles from "@/lib/handles.json";
import { XImport } from "@/components/XImport";

const stamp = (t: string | null) => t ? day(t) + " · " + t.slice(11,16) + " UTC" : "—";
const duration = (s: number) => s < 60 ? s + "s" : s < 3600 ? Math.floor(s / 60) + "m" :
  Math.floor(s / 3600) + "h " + Math.floor(s / 60) % 60 + "m";

function Availability({feed}: {feed: SocialCreator["bluesky" | "mastodon" | "youtube"]}) {
  const label = feed.status === "fresh" ? "Current" : feed.status === "stale" ? "Stale" :
    feed.staleReason === "disabled" ? "Off" : feed.staleReason === "not_started" ? "Waiting" :
    feed.staleReason === "unmapped" ? "Unmapped" : "Unavailable";
  return <span className={"data-state " + feed.status}>{label}</span>;
}

function Tags({creator}: {creator: SocialCreator}) {
  const t = creator.mastodon;
  const peak = Math.max(1, ...t.days.map(d => d.uses));
  return <section className="panel feed-box">
    <div className="feed-head"><Hash size={19} color="#b09aff"/><h2>Mastodon</h2><Availability feed={t}/></div>
    {t.days.length ? <>
      <div className="big-reading">{integer(uses(creator))} <span>uses of #{t.tag}</span></div>
      <div className="daily-bars" aria-label="Tag uses per UTC day">
        {t.days.map(d => <div key={d.date} aria-label={day(d.date) + ", " + d.uses + " uses by " + d.accounts + " accounts"}
          title={day(d.date) + " · " + d.uses + " uses · " + d.accounts + " accounts"}>
          <strong>{integer(d.uses)}</strong>
          <i data-empty={d.uses === 0} style={{height: (d.uses / peak * 52) + "px"}}/>
          <small>{day(d.date)}</small>
        </div>)}
      </div>
    </> : <p>Waiting for a verified six-day history for #{t.tag}.</p>}
    <p>Six complete UTC days as seen by mastodon.social. Anyone can use the hashtag.</p>
    <div className="source-line"><span>{stamp(t.observedAt)}</span>
      <a href={t.sourceUrl!} target="_blank" rel="noreferrer">Tag data <ExternalLink size={13}/></a></div>
  </section>;
}

function Sky({creator}: {creator: SocialCreator}) {
  const b = creator.bluesky;
  return <section className="panel feed-box">
    <div className="feed-head"><UsersRound size={19} color="#62bffe"/><h2>Bluesky</h2><Availability feed={b}/></div>
    <div className="big-reading">{integer(b.authors)} <span>distinct authors</span></div>
    <dl className="sky-window">
      <div><dt>Matching posts</dt><dd>{integer(b.posts)}</dd></div>
      <div><dt>Observed window</dt><dd>{b.coverageSeconds ? duration(b.coverageSeconds) : "—"}</dd></div>
      <div><dt>Stream gaps to date</dt><dd>{integer(b.gapCount)}</dd></div>
    </dl>
    <p>{!b.coverageSeconds ? "Waiting for the public stream." : b.status === "stale" ?
      "Stream interrupted. These counts cover the last observed window." :
      b.coverageSeconds < 86400 ? "Partial window. Counts build up to 24 hours." : "Rolling 24 hours."} Matches include replies. Names can be ambiguous.</p>
    <div className="source-line"><span>{stamp(b.until)}</span>
      <a href={b.sourceUrl!} target="_blank" rel="noreferrer">Jetstream <ExternalLink size={13}/></a></div>
  </section>;
}

function Trend({creator}: {creator: SocialCreator}) {
  const s = creator.signal;
  return <details className="trend">
    <summary><span className="symbol">Daily signal</span><strong className={s.direction || ""}>{signalTitle(s)}</strong>
      <span className="hint">{day(s.dates[0])} → {day(s.dates[1])}</span></summary>
    <p>We compare distinct accounts on each platform over two complete UTC days. Both platforms must report at least {s.minAccounts} accounts on each day and agree on direction. Gaps, stale data and smaller samples block confirmation.</p>
    <div className="signal-lines">{s.dates.map(date => {
      const b = creator.bluesky.daily.find(d => d.date === date);
      const t = creator.mastodon.days.find(d => d.date === date);
      return <div key={date}><strong>{day(date)}</strong><span>Bluesky {integer(b?.authors ?? null)}</span>
        <span>Mastodon {integer(t?.accounts ?? null)}</span></div>;
    })}</div>
    <p>A dash means no complete observation. Accounts can include bots. This experimental signal has no effect on practice prices.</p>
  </details>;
}

function CounterHistory({points}:{points:[number,number][]}){
  if(!points.length)return null;
  if(points.length===1)return <small className="first-counter">First reading saved · waiting for the next check</small>;
  const low=Math.min(...points.map(p=>p[1])), high=Math.max(...points.map(p=>p[1]));
  const first=points[0][0],last=points.at(-1)![0];
  const x=(t:number)=>8+484*(t-first)/(last-first);
  const y=(v:number)=>low===high?44:78-(v-low)*68/(high-low);
  const stamp=(t:number)=>new Date(t*1000).toISOString().slice(5,16).replace("T"," ");
  return <details className="video-history">
    <summary>{points.length} readings · {integer(points[0][1])} → {integer(points.at(-1)![1])} views</summary>
    <svg viewBox="0 0 500 90" role="img" aria-label="Cumulative YouTube views by collection time">
      {points.map(([t,n],i)=>{
        const prev=points[i-1];
        return <g key={t}>
          {prev&&t-prev[0]<=5400&&<line x1={x(prev[0])} x2={x(t)} y1={y(prev[1])} y2={y(n)} stroke="currentColor" strokeWidth={2}/>}
          <circle cx={x(t)} cy={y(n)} r={3} fill="currentColor"><title>{stamp(t)} UTC · {integer(n)}</title></circle>
        </g>
      })}
    </svg>
    <div className="counter-table">{points.slice().reverse().map(([t,n])=>
      <div className="source-line" key={t}><time>{stamp(t)} UTC</time><strong>{integer(n)}</strong></div>)}</div>
    <p>Hourly checks over the past 24 hours. Breaks show gaps over 90 minutes. Counters can lag or be revised.</p>
  </details>
}

function Videos({creator}: {creator: SocialCreator}) {
  const y = creator.youtube;
  const [all, setAll] = useState(false);
  return <section className="panel feed-box videos">
    <div className="feed-head"><TvMinimalPlay size={20} color="#ff6666"/><h2>YouTube</h2><Availability feed={y}/></div>
    {y.videos.length ? <>
      <div className="source-line"><span>{y.mode === "atom" ? "Public feed" : "Data API"} · {stamp(y.observedAt)}</span>
        <a href={y.sourceUrl!} target="_blank" rel="noreferrer">{y.channelName} <ExternalLink size={13}/></a></div>
      <div className="video-row hint"><span>Latest uploads</span><span>Cumulative views</span></div>
      {y.videos.slice(0, all ? undefined : 3).map(v =>
        <div key={v.id}><a className="video-row" href={v.url} target="_blank" rel="noreferrer">
          <div>{v.title} <ExternalLink size={12}/>
            <small>{day(v.publishedAt, true)}{v.likes !== null && " · " + integer(v.likes) + " likes"}
              {v.comments !== null && " · " + integer(v.comments) + " comments"}</small></div>
          <strong>{integer(v.views)}</strong>
        </a><CounterHistory points={y.observations?.[v.id]??[]}/></div>)}
      {y.videos.length > 3 && <button className="more" onClick={() => setAll(!all)}>{all ? "Show fewer" : "All " + y.videos.length + " uploads"}</button>}
    </> : <p>{!y.channelId ? "No verified channel mapping for this creator." :
      y.staleReason === "disabled" ? "Video collection is off on this server." :
      "No verified video counts available."} {y.sourceUrl && <a href={y.sourceUrl} target="_blank" rel="noreferrer">View channel <ExternalLink size={13}/></a>}</p>}
  </section>;
}

const fields = {dailymotion:"video titles",peertube:"video titles",lemmy:"post titles",hackernews:"stories & comments"};
const urls = {dailymotion:"https://www.dailymotion.com/video/",lemmy:"https://lemmy.world/post/",hackernews:"https://news.ycombinator.com/item?id="};

function CoveragePanel({creator}:{creator:SocialCreator}){
  return <section className="panel feed-box coverage-panel">
    <div className="feed-head"><h2>Public mentions</h2><span className="symbol">Past 90 days</span></div>
    <p>Matches in recent search results. A post can mention multiple creators. Open a source for its sample size and recent matches.</p>
    {(Object.keys(names) as Provider[]).map(k=>{
      const row=creator.coverage[k];
      return <details key={k}>
        <summary><strong>{names[k]}</strong><small>{fields[k]}</small>
          <span className={row.status==="fresh"?"":"accent"}>{row.status==="fresh"?integer(row.count):row.status}</span>
        </summary>
        <p>{row.count===null?"No verified sample yet.":integer(row.count)+" matches in "+row.examined+" results checked (limit "+row.limit+"). "+stamp(row.observedAt)+"."}
          {" "}<a href={row.sourceUrl!} target="_blank" rel="noreferrer">Search data <ExternalLink size={12}/></a></p>
        {row.latest.map(m=><div className="mention-item" key={m.id}>
          {k==="peertube"?<span>{day(m.publishedAt)} · {integer(m.views??null)} views · {integer(m.likes??null)} likes</span>:
            <a target="_blank" rel="noreferrer" href={urls[k]+m.id}>{day(m.publishedAt)} · Open {k==="dailymotion"?"video":"post"} <ExternalLink size={12}/></a>}
          {m.comments!=null && <span>{integer(m.comments)} comments</span>}
        </div>)}
      </details>
    })}
    <p>These samples can miss posts and include unrelated names. Video counts belong to matching clips, which anyone can upload.</p>
    {creator.twitchLogin&&<Link className="see-all" href={"/streams?channel="+creator.twitchLogin}>See {creator.name} on the Twitch board <ArrowUpRight size={16}/></Link>}
  </section>;
}

type Sort = "TikTok" | "YouTube" | "Mastodon" | "Bluesky" | Provider;
function Selector({creators, chosen, by, setBy, community}: {community:boolean; creators: SocialCreator[]; chosen: SocialCreator; by:Sort; setBy:(sort:Sort)=>void}) {
  const [search, setSearch] = useState("");

  const score = (c: SocialCreator) => by==="TikTok" ? null : by==="YouTube" ? c.youtube.videos[0]?.views ?? null : by === "Mastodon" ? uses(c) : by==="Bluesky" ? c.bluesky.authors : c.coverage[by].count;
  const source = (c: SocialCreator) => by==="TikTok" ? {status:"profile"} : by==="YouTube" ? c.youtube : by === "Mastodon" ? c.mastodon : by==="Bluesky" ? c.bluesky : c.coverage[by];
  const matches = creators.filter(c => (c.name + " " + c.symbol + " " + handles[c.symbol as keyof typeof handles]).toLowerCase().includes(search.toLowerCase().trim()))
    .sort((a,b) => Number(source(b).status === "fresh") - Number(source(a).status === "fresh") ||
      (score(b) ?? -1) - (score(a) ?? -1) || a.name.localeCompare(b.name));
  return <aside className="panel feed-chooser">
    <label className="search"><Search size={16}/><input aria-label="Find a creator" type="search" value={search} placeholder="Find a creator" onChange={e => setSearch(e.target.value)}/></label>
    <div className="tabs primary-tabs">{(["TikTok","YouTube"] as const).map(p=><button key={p} aria-pressed={by===p} onClick={()=>setBy(p)}>{p}</button>)}</div>
    {community&&<details className="other-sources"><summary>More sources</summary><div className="tabs">{(["dailymotion","peertube","lemmy","hackernews","Mastodon","Bluesky"] as const).map(p => <button key={p} aria-pressed={by === p} onClick={() => setBy(p)}>{p==="Mastodon"||p==="Bluesky"?p:names[p]}</button>)}</div></details>}
    <div className="source-line"><span>Creator</span><span>{by==="TikTok"?"Profile":by==="YouTube"?"Latest upload views":by === "Mastodon" ? "6D tag uses" : by==="Bluesky" ? "Authors · ≤24h" : "90D matches · sample"}</span></div>
    <div className="creator-list">
      {matches.map(c => <Link key={c.symbol} href={"/social?creator=" + c.symbol}
        aria-current={chosen.symbol === c.symbol ? "page" : undefined} scroll={false}>
        <Avatar market={c} size={28}/>{c.name}<strong>{by==="TikTok"?"↗":source(c).status === "stale" ? "Stale" : integer(score(c))}</strong></Link>)}
      {!matches.length && <p>No matching creator.</p>}
    </div>
  </aside>;
}

export default function Dashboard() {
  const { data, failed, retry } = useSocial();
  const platform=useSearchParams()?.get("platform");
  const [by,setBy]=useState<Sort>(platform==="youtube"?"YouTube":"TikTok");
  const symbol = useSearchParams()?.get("creator")?.toUpperCase() || "MRBEAST";
  const c = data?.creators.find(row => row.symbol === symbol);
  return <>
    <div className="social-head">
      <div><div className="eyebrow"><Radio size={17}/> Creator research</div><h1>Social feeds</h1>
        <p>Explore TikTok and YouTube profiles, follow live Twitch audiences and compare saved social metrics.</p></div>
      <div className="source-links"><a href="#profiles">Compare files</a><Link href="/credits#coverage">Feed coverage</Link><Link href="/guide#social">How we measure <ArrowUpRight size={16}/></Link></div>
    </div>
    {failed ? <div className="warning" role="alert">Social feeds unavailable. <button onClick={retry}>Retry</button></div> :
      !data ? <p role="status">Loading social feeds…</p> :
      !c ? <p>Creator not found. <Link className="accent" href="/social">Reset selection</Link></p> :
      <div className="research-grid">
        <Selector creators={data.creators} chosen={c} community={data.community!==false} by={by} setBy={setBy}/>
        <div className="feed-detail">
          <div className="selected-creator"><Avatar market={c} size={50}/>
            <div><h2>{c.name}</h2><span className="symbol">{c.symbol}</span></div>
            {data.community!==false&&<Link href={"/markets/" + c.symbol}>Article practice market <ArrowUpRight size={16}/></Link>}
          </div>
          {by==="YouTube"&&<Videos key={c.symbol} creator={c}/>}
          <Major key={"major"+c.symbol} creator={c}/>
          {by!=="YouTube"&&<Videos key={c.symbol} creator={c}/>}
          {data.community!==false&&<details className="secondary-data"><summary>Community mentions and search samples</summary>
          <CoveragePanel key={"mentions"+c.symbol} creator={c}/>
          <div className="feed-pair"><Tags creator={c}/><Sky creator={c}/></div>
          <Trend creator={c}/>
          </details>}
        </div>
      </div>}
    <Inspector/>
    <section className="panel feed-box x-data" id="x">
      <div className="feed-head"><h2>X post analytics</h2><span className="symbol">Private import</span></div>
      <p>Automatic X view counts require paid API access. Inspect an authorized export here. Imported posts stay separate from creator signals.</p>
      <XImport/>
    </section>
    <Reports/>
  </>;
}
