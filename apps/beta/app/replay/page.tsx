"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, ArrowUpRight, Check, EyeOff, RotateCcw, TrendingDown, TrendingUp, X } from "lucide-react";
import { Avatar, Change } from "@/components/Visuals";
import { day, integer, useAttention, type AttentionMarket, type Point } from "@/lib/attention";
import s from "./replay.module.css";

const count = 5;
type Pick = "Long" | "Short";
type Round = { market: AttentionMarket; points: Point[]; answer: Pick; move: number };

function candidates(markets: AttentionMarket[]) {
  return markets.filter(m => m.status !== "unavailable").map(market => {
    const windows: Round[] = [];
    for (let i = 7; i < market.series.length; i++) {
      const points = market.series.slice(i - 7, i + 1);
      const base = points[6].views, last = points[7].views;
      if (!base || last === base || !points.every((p, j) =>
        Date.parse(p.date) === Date.parse(points[0].date) + j * 86_400_000)) continue;
      windows.push({ market, points, answer: last > base ? "Long" : "Short", move: (last - base) * 100 / base });
    }
    return windows;
  }).filter(windows => windows.length);
}

function draw(pool: Round[][]) {
  const remaining = [...pool];
  return Array.from({ length: count }, () => {
    const [choices] = remaining.splice(Math.floor(Math.random() * remaining.length), 1);
    return choices[Math.floor(Math.random() * choices.length)];
  });
}

function ReplayChart({ points, reveal }: { points: Point[]; reveal: boolean }) {
  // Keep day eight out of the axis scale and accessible text until the call.
  const visible = points.slice(0, reveal ? 8 : 7);
  const views = visible.map(p => p.views);
  const low = Math.min(...views), range = Math.max(...views) - low;
  const coords = visible.map(({ views }, i) => [24 + 84 * i, range ? 190 - 164 * (views - low) / range : 108]);
  const path = coords.slice(0, 7).join(" ");
  return <div className={s.chart}>
    <svg viewBox="0 0 636 216" role="img" aria-label={visible.map(p => day(p.date) + ", " + integer(p.views) + " views").join(". ")}>
      <defs><linearGradient id="replay-fill" x2="0" y2="1"><stop stopColor="#ff7849" stopOpacity=".32"/><stop offset="1" stopColor="#ff7849" stopOpacity="0"/></linearGradient></defs>
      {[26,67,108,149,190].map(y => <path key={y} d={"M4 " + y + "H632"} stroke="#ffffff20" strokeDasharray="3 6"/>)}
      <path d="M528 0V216" stroke="#ffffff42" strokeDasharray="4 4"/>
      <polygon points={"24,216 " + path + " 528,216"} fill="url(#replay-fill)"/>
      <polyline points={path} stroke="#ff7849" strokeWidth={3.5} strokeLinejoin="round" fill="none"/>
      {reveal ? <polyline points={coords.slice(6).join(" ")} stroke={views[7] > views[6] ? "#5ae1aa" : "#ff627e"} strokeWidth={4} fill="none"/>
        : <text x="585" y="120" fontSize="36" fontWeight="600" fill="#ff7849">?</text>}
      {coords.map(([x,y],i) => <circle key={i} cx={x} cy={y} r={i === visible.length - 1 ? 7 : 4.5} fill="#121318" stroke="#fff" strokeWidth={2.5}>
        <title>{day(points[i].date)} · {integer(views[i])} views</title></circle>)}
    </svg>
    <div className={s.row}>{[0, 3, 6, 7].map(i => <span key={i}>{day(points[i].date)}</span>)}</div>
  </div>;
}

function Game({ pool }: { pool: Round[][] }) {
  const [rounds, setRounds] = useState(() => draw(pool));
  const [calls, setCalls] = useState<Pick[]>([]);
  const [at, setAt] = useState(0);
  const score = calls.filter((call, i) => call === rounds[i].answer).length;
  if (at === count) return <section className={s.card} aria-live="polite">
    <div className={s.row}><h2>{score} of {count} correct</h2><span>Final score</span></div>
    {rounds.map(({market, points, move, answer}, i) => <Link key={market.symbol} className={s.result} href={"/markets/" + market.symbol}>
      <Avatar market={market} size={36}/>
      <div><strong>{market.name}</strong><small>{day(points[7].date, true)} · You called {calls[i]}</small></div>
      <Change value={move}/>
      {calls[i] === answer ? <Check className="up" aria-label="Correct"/> : <X className="down" aria-label="Missed"/>}
      <ArrowUpRight size={16}/>
    </Link>)}
    <button className="action" onClick={() => { setRounds(draw(pool)); setAt(0); setCalls([]); }}><RotateCcw size={17}/> Play again</button>
  </section>;

  const { market, points, move, answer } = rounds[at];
  const call = calls[at], reveal = Boolean(call), current = points[reveal ? 7 : 6];
  return <section className={s.card}>
    <div className={s.row} aria-live="polite">
      <span>Round {at + 1} / {count}</span>
      <div className={s.progress} aria-hidden>{rounds.map((r,i) => <i key={i} className={calls[i] ? calls[i] === r.answer ? "up" : "down" : i === at ? "accent" : ""}/>)}</div>
      <span>{score} correct</span>
    </div>
    <div className={s.row}>
      <div className={s.name}>{reveal ? <><Avatar market={market}/><Link href={"/markets/" + market.symbol}>{market.name} ↗</Link></>
        : <><EyeOff size={22} className="accent"/> Hidden creator</>}</div>
      <div className={s.value}><strong>{integer(current.views)}</strong><small>Views · {day(current.date, true)}</small></div>
    </div>
    <ReplayChart points={points} reveal={reveal}/>
    <div className={s.outcome} aria-live="polite">
      {reveal ? <><strong className={call === answer ? "up" : "down"}>{call === answer ? "Correct" : "Missed"}</strong>
        You called {call} · {integer(points[6].views)} → {integer(current.views)} <Change value={move} pill/></>
        : <>Did views rise or fall on {day(points[7].date, true)}?</>}
    </div>
    {reveal ? <button className="action" onClick={() => setAt(at + 1)}>
      {at === count - 1 ? "See results" : "Next round"} <ArrowRight size={17}/></button>
      : <div className={s.picks}>
        <button className="up" onClick={() => setCalls([...calls, "Long"])}><TrendingUp size={20}/> Long · Rise</button>
        <button className="down" onClick={() => setCalls([...calls, "Short"])}><TrendingDown size={20}/> Short · Fall</button>
      </div>}
    <div className={s.source}>{market.status === "stale" ? "Cached history" : "Historical data"} · English Wikipedia · UTC
      {reveal && <a href={market.sourceUrl} target="_blank" rel="noopener noreferrer">Verify data ↗</a>}</div>
  </section>;
}

export default function ReplayPage() {
  const { markets, loading, retry } = useAttention();
  const pool = candidates(markets);
  return <main className={"beta-container " + s.wrap}>
    <h1>Replay challenge</h1>
    <p>Seven days of Wikipedia views. Call the next move for five creators. Flat days are skipped. Your portfolio stays unchanged.</p>
    {pool.length >= count ? <Game pool={pool}/> : <div className={s.card} role="status">{loading ? "Loading history…" :
      <>We need five creators with enough history to play. <button className="action" onClick={retry}>Retry</button></>}</div>}
  </main>;
}
