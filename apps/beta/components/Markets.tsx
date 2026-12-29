"use client";
import { useEffect, useState } from "react";
import { ArrowRight, ArrowUpRight, ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Search, Star } from "lucide-react";
import Link from "next/link";
import { useAttention, day, integer, type AttentionMarket } from "@/lib/attention";
import { Avatar, Chart, Change, Spark } from "./Visuals";

const key = "heatwave.stars.v1";
function useStars() {
  const [symbols, set] = useState<string[]>([]);
  const [issue, warn] = useState(false);
  useEffect(() => {
    function read() {
      try {
        const saved = JSON.parse(localStorage.getItem(key) || "[]");
        if (Array.isArray(saved)) set(saved.filter(s => typeof s === "string"));
      } catch { warn(true); }
    }
    read();
    window.addEventListener("storage", read);
    return () => window.removeEventListener("storage", read);
  }, []);
  function toggle(s: string) {
    const next = symbols.includes(s) ? symbols.filter(item => item !== s) : [...symbols,s];
    set(next);
    try { localStorage.setItem(key, JSON.stringify(next)); }
    catch { warn(true); }
  }
  return {symbols, toggle, issue};
}
function StarButton({m, stars}: {m: AttentionMarket; stars: ReturnType<typeof useStars>}) {
  const saved = stars.symbols.includes(m.symbol);
  return <button className="icon-btn star" aria-pressed={saved}
    aria-label={(saved ? "Remove " : "Save ") + m.name + (saved ? " from watchlist" : " to watchlist")}
    onClick={() => stars.toggle(m.symbol)}><Star size={17} fill={saved ? "currentColor" : "none"}/></button>;
}
export function SaveMarket({market}: {market: AttentionMarket}) {
  const stars = useStars();
  return <div className="save-market"><StarButton m={market} stars={stars}/>{stars.issue && <small>Can’t save in this browser</small>}</div>;
}

export function Status({market: m}: {market: AttentionMarket}) {
  return <span className={"data-state " + m.status}>
    {m.status === "fresh" ? "Daily" : m.status === "stale" ? "Stale" : "Unavailable"}
  </span>;
}

export function Preview() {
  const {markets,loading,retry} = useAttention();
  const [index, set] = useState(0);
  const choices = ["MRBEAST", "KAI", "ISHOW", "ADDISON", "CLAV", "RAIN"].map(s => markets.find(m => m.symbol === s))
    .filter((m): m is AttentionMarket => !!m?.series.length);
  const m = choices.length ? choices[index % choices.length] : markets.find(m => m.series.length);
  return <aside className="preview panel" aria-label="Market preview">
    {!m ? <div className="empty" role="status">{loading ? "Loading market history…" :
      <>Creator history is unavailable.<button className="secondary" onClick={retry}>Try again</button></>}</div> :
    <>
      <div className="preview-top">
        <Avatar market={m} size={48}/>
        <div className="preview-name" aria-live="polite"><h2>{m.name}</h2><span className="symbol">{m.symbol}</span></div>
        <button className="icon-btn" disabled={choices.length < 2} aria-label="Previous creator" onClick={() => set((index + choices.length - 1) % choices.length)}><ChevronLeft size={17}/></button>
        <button className="icon-btn" disabled={choices.length < 2} aria-label="Next creator" onClick={() => set((index + 1) % choices.length)}><ChevronRight size={17}/></button>
      </div>
      <Chart key={m.symbol} market={m}/>
      <div className="preview-foot"><Status market={m}/><span>Wikipedia</span>
        <Link href={"/markets/" + m.symbol}>View market <ArrowUpRight size={16}/></Link>
      </div>
    </>}
  </aside>;
}

const tabs = ["Most viewed","Gainers","Losers","Watchlist"];
type Sort = "name" | "views" | "changePct";
export function Board({home = false}: {home?: boolean}) {
  const {markets,loading,error} = useAttention();
  const [tab,setTab] = useState(0);
  const [query,search] = useState("");
  const [sort,order] = useState<Sort>("views");
  const [desc,reverse] = useState(true);
  const stars = useStars();
  const stale = markets.filter(m => m.status !== "fresh").length;
  const matching = markets.filter(m =>
    (tab === 0 || (tab === 1 && (m.changePct ?? 0) > 0) || (tab === 2 && (m.changePct ?? 0) < 0)
      || (tab === 3 && stars.symbols.includes(m.symbol))) &&
    (m.name + " " + m.symbol).toLowerCase().includes(query.toLowerCase().trim())
  ).sort((a,b) => {
    if (a[sort] == null || b[sort] == null) return Number(a[sort] == null) - Number(b[sort] == null);
    return (desc ? -1 : 1) * (sort === "name" ? a.name.localeCompare(b.name) : a[sort]! - b[sort]!);
  });
  const rows = home ? matching.slice(0,5) : matching;
  const dates = new Set(markets.filter(m => m.asOf).map(m => m.asOf));
  const sameDay = dates.size === 1;
  function select(t: number) {
    setTab(t); order(t === 1 || t === 2 ? "changePct" : "views"); reverse(t !== 2);
  }
  function header(k: Sort, label: string) {
    return <button onClick={() => { order(k); reverse(k === sort ? !desc : k !== "name"); }}>
      {label}{sort === k && (desc ? <ArrowDown size={13}/> : <ArrowUp size={13}/>)}
    </button>;
  }
  return <section className="board" aria-label="Creator rankings">
    <div className="board-title">
      {home ? <h2>Creator markets</h2> : <h1>Article practice</h1>}
      {home && <Link className="see-all" href="/markets">View all markets <ArrowRight size={16}/></Link>}
      {!home && <label className="search"><Search size={18}/><input type="search" placeholder="Search creators or symbols" aria-label="Search markets" value={query} onChange={e => search(e.target.value)}/></label>}
    </div>
    <div className="filters">
      <div role="group" aria-label="Market filter" className="tabs">
        {tabs.map((label,t) => <button key={label} aria-pressed={tab === t} onClick={() => select(t)}>
          {t === 3 && <Star size={14}/>}{label}
        </button>)}
      </div>
      <span className="hint">{sameDay ? day([...dates][0], true) + " UTC · " : ""}Wikipedia views</span>
    </div>
    {!!stale && <div className="warning">{stale} of {markets.length} markets have delayed or unavailable data. New positions are paused on those markets.</div>}
    {stars.issue && <p className="warning">Can’t save your watchlist in this browser.</p>}
    <div className="market-list">
      <div className="list-row columns"><span/>{header("name","Creator")}{header("views","Daily views")}{header("changePct","1D change")}<span>14D trend</span><span/></div>
      {rows.map(m => <div key={m.symbol} className="list-row market">
        <StarButton m={m} stars={stars}/>
        <Link className="market-link" href={"/markets/" + m.symbol}>
          <Avatar market={m}/>
          <span className="creator-info"><strong>{m.name}</strong><span className="symbol">{m.symbol}</span></span>
        </Link>
        <span className="count">{integer(m.views)}
          {(!sameDay || m.status !== "fresh") && <small>{day(m.asOf)} {m.status !== "fresh" && m.status}</small>}
        </span>
        <Change value={m.changePct}/>
        <span className="trend"><Spark market={m}/></span>
        <ArrowUpRight size={18} className="visit"/>
      </div>)}
      {!rows.length && <div className="empty" role="status">{loading ? "Loading creators…" : error ? "No data available." :
        tab === 3 && !stars.symbols.length ? "Star a creator to save them on this device." :
        <>No creators match this filter.<button className="secondary" onClick={() => {search("");select(0);}}>Clear filters</button></>}</div>}
    </div>
    {!home && <p className="hint summary" role="status">{matching.length} of {markets.length} creators · Watchlist saved in this browser</p>}
  </section>;
}
