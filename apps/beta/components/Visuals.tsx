"use client";
import { useId, useState, type PointerEvent, type KeyboardEvent } from "react";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { day, direction, integer, percent, type AttentionMarket, type Point } from "@/lib/attention";
import portraits from "@/lib/portraits.json";

export function Avatar({market, size = 42}: {market: Pick<AttentionMarket, "symbol" | "name">; size?: number}) {
  const photo = portraits[market.symbol as keyof typeof portraits] as {file: string} | undefined;
  const initials = market.name.split(" ").map(w => w[0]).join("").slice(0,2);
  const hue = market.symbol.split("").reduce((h,c) => (h * 31 + c.charCodeAt(0)) % 360, 16);
  return <span className="portrait" style={{
    width: size, height: size, fontSize: size * .34, color: "hsl(" + hue + " 80% 84%)",
    backgroundColor: "hsl(" + hue + " 32% 21%)",
  }} aria-hidden>
    {photo ? <img src={photo.file} alt="" width={size} height={size}/> : initials}
  </span>;
}

export function Change({value, pill = false}: {value: number | null; pill?: boolean}) {
  return <span className={"change " + direction(value) + (pill ? " pill" : "")}>
    {value ? (value > 0 ? <ArrowUpRight size={15}/> : <ArrowDownRight size={15}/>) : null}{percent(value)}
  </span>;
}

function points(data: Point[], width: number, height: number, pad: number) {
  const values = data.map(p => p.views);
  const min = Math.min(...values);
  const diff = Math.max(...values) - min;
  return data.map((p, i) => ({
    x: pad + i * (width - pad * 2) / Math.max(1, data.length - 1),
    y: diff ? height - pad - ((p.views - min) / diff) * (height - 2 * pad) : height / 2,
  }));
}

export function Spark({market}: {market: AttentionMarket}) {
  const id = useId().replace(/[^a-z0-9_]/gi,"");
  if (market.series.length < 2) return <>—</>;
  const path = points(market.series.slice(-14), 126, 38, 2).map(p => p.x + "," + p.y).join(" ");
  return <svg className={"spark " + direction(market.changePct)} viewBox="0 0 126 38" aria-label="Last 14 days" role="img">
    <defs><linearGradient id={id} x2="0" y2="1"><stop stopColor="currentColor" stopOpacity=".20"/><stop offset="1" stopColor="currentColor" stopOpacity="0"/></linearGradient></defs>
    <polygon points={"2,38 " + path + " 124,38"} fill={"url(#" + id + ")"}/>
    <polyline points={path} stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" fill="none"/>
  </svg>;
}

export function Chart({market, large = false}: {market: AttentionMarket; large?: boolean}) {
  const id = useId().replace(/[^a-z0-9_]/gi,"");
  const [span, setSpan] = useState(30);
  const [hover, setHover] = useState<number | null>(null);
  const data = market.series.slice(-span);
  if (data.length < 2) return <p className="empty">No verified history yet.</p>;
  const end = data.length - 1;
  const at = hover == null ? end : Math.min(hover,end);
  const previous = at > 0 ? data[at - 1] : market.series[market.series.length - data.length - 1];
  const change = previous?.views ? (data[at].views / previous.views - 1) * 100 : null;
  const width = 540, height = 170, pad = 10;
  const coords = points(data,width,height,pad);
  const low = Math.min(...data.map(p => p.views));
  const high = Math.max(...data.map(p => p.views));
  const path = coords.map(p => p.x + "," + p.y).join(" ");
  const x = coords[at].x / width * 100, y = coords[at].y / height * 100;
  function inspect(event: PointerEvent<HTMLDivElement>) {
    const {left,width: w} = event.currentTarget.getBoundingClientRect();
    const fraction = ((event.clientX - left) / w * width - pad) / (width - pad * 2);
    setHover(Math.max(0, Math.min(end, Math.round(fraction * end))));
  }
  function move(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape" || event.key === "End") setHover(null);
    else if (event.key === "Home") setHover(0);
    else if (event.key === "ArrowRight") setHover(Math.min(at + 1,end));
    else if (event.key === "ArrowLeft") setHover(Math.max(at - 1,0));
    else return;
    event.preventDefault();
  }
  return <div className={"chart" + (large ? " large" : "")}>
    <div className="chart-head">
      <div>
        <span className="hint">Daily views · {day(data[at].date, large)}</span>
        <div className="chart-figure">{integer(data[at].views)} <Change value={change} pill/></div>
      </div>
      <div role="group" aria-label="Chart range" className="ranges">{[7,30,90].map(n =>
        <button key={n} aria-pressed={span === n} onClick={() => { setSpan(n); setHover(null); }}>{n}D</button>)}</div>
    </div>
    <div className="plot" tabIndex={0} role="slider" aria-label={market.name + " daily Wikipedia views"}
      aria-valuemin={0} aria-valuemax={end} aria-valuenow={at}
      aria-valuetext={day(data[at].date,true) + ", " + integer(data[at].views) + " views"}
      onPointerMove={inspect} onPointerDown={inspect} onPointerLeave={e => { if (e.pointerType !== "touch") setHover(null); }}
      onKeyDown={move} onBlur={() => setHover(null)}>
      <svg viewBox="0 0 540 170" preserveAspectRatio="none" aria-hidden>
        <defs>
          <linearGradient id={id} x2="0" y2="1"><stop stopColor="#ff762d" stopOpacity=".37"/><stop offset="1" stopColor="#ff4c25" stopOpacity="0"/></linearGradient>
          <linearGradient id={id+"line"}><stop stopColor="#ff5338"/><stop offset="1" stopColor="#ffad55"/></linearGradient>
        </defs>
        {[10,47.5,85,122.5,160].map(v => <path key={v} d={"M0 "+v+"H540"} stroke="#ffffff22" strokeDasharray="3 5"/>)}
        <polygon points={"10,170 " + path + " 530,170"} fill={"url(#" + id + ")"}/>
        <polyline points={path} stroke={"url(#" + id + "line)"} strokeWidth="2.35" fill="none"
          strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>
      </svg>
      {large && <div className="scale" aria-hidden>{(high === low ? [0.5] : [0, .5, 1]).map(n =>
        <span key={n} style={{top: (pad + (height - 2*pad)*n) / height * 100 + "%"}}>
          {integer(Math.round(high - n*(high - low)))}
        </span>)}</div>}
      {hover != null && <div className="cursor" style={{left: x+"%"}}/>}
      <div className="point" style={{left: x+"%", top: y+"%"}}/>
    </div>
    <div className="axis">{[0, .25, .5, .75, 1].map(n => <span key={n}>{day(data[Math.round(end * n)].date)}</span>)}</div>
  </div>;
}
