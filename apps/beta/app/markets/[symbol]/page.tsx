"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ArrowUpRight, ExternalLink } from "lucide-react";
import { useAttention, day, integer } from "@/lib/attention";
import PaperTicket from "@/components/PaperTicket";
import { SocialBrief } from "@/components/SocialBrief";
import { Avatar, Chart, Change } from "@/components/Visuals";
import { SaveMarket, Status } from "@/components/Markets";

export default function Detail() {
  const symbol = useParams<{symbol:string}>()?.symbol ?? "";
  const {markets, loading, error} = useAttention();
  const market = markets.find(m => m.symbol === symbol.toUpperCase());
  if (!market) return <main className="beta-container empty" role="status">
    {loading ? "Loading market…" : <><h1>{error ? "Data unavailable" : "Market not found"}</h1>
      <Link className="secondary" href="/markets">Back to markets</Link></>}
  </main>;
  const {series, asOf, views} = market;
  const values = series.slice(-7).map(p => p.views);
  const prior = series.at(-8)?.views;
  return <main className="beta-container detail">
    <Link href="/markets" className="back"><ArrowLeft size={15}/> All markets</Link>
    <div className="detail-grid">
      <div>
        <div className="panel detail-panel">
          <div className="preview-top">
            <Avatar market={market} size={52}/>
            <div className="preview-name"><h1>{market.name}</h1><span className="symbol">{market.symbol}</span></div>
            <Status market={market}/><SaveMarket market={market}/>
          </div>
          {market.status !== "fresh" && <p className="warning">{market.status === "stale"
            ? "Showing the last verified count. New positions are paused until the feed updates."
            : "No verified count yet. Practice trading is paused."}</p>}
          <Chart key={market.symbol} market={market} large/>
          <dl className="stats">
            <div><dt>7D change</dt><dd><Change value={prior && views !== null ? 100 * (views / prior - 1) : null}/></dd></div>
            <div><dt>7D high</dt><dd>{integer(values.length === 7 ? Math.max(...values) : null)}</dd></div>
            <div><dt>7D low</dt><dd>{integer(values.length === 7 ? Math.min(...values) : null)}</dd></div>
          </dl>
        </div>
      </div>
      <div className="ticket"><PaperTicket market={market}/></div>
      <section className="source-note">
        <SocialBrief symbol={market.symbol}/>
        <h2>What moves this market?</h2>
        <p>Every point counts daily views of the English Wikipedia article for {market.name}. {asOf ? "The last complete day available is " + day(asOf,true) + " UTC." : "Waiting for a verified daily count."} The percentage beside the count compares it with the previous day.</p>
        <p>Each refresh checks the article identity and dates. {market.checkedAt ? "Last checked " + new Date(market.checkedAt).toISOString().slice(0,16).replace("T"," ") + " UTC." : "Showing archived history while the first check runs."}</p>
        <div className="source-links">
          <a href={market.sourceUrl} target="_blank" rel="noreferrer">Source data <ExternalLink size={14}/></a>
          <Link href="/guide">How it works <ArrowUpRight size={15}/></Link>
        </div>
      </section>
    </div>
  </main>;
}
