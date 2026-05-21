"use client";

import Link from "next/link";
import type { MarketSummary } from "@/lib/types";
import { formatRelativeTime } from "@/lib/formatRelativeTime";

function MiniSparkline({ values, positive }: { values: number[]; positive: boolean }) {
  if (!values.length) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 80;
  const h = 28;
  const pts = values
    .map((v, i) => {
      const x = (i / (values.length - 1 || 1)) * w;
      const y = h - ((v - min) / range) * h;
      return `${x},${y}`;
    })
    .join(" ");
  const stroke = positive ? "#16a34a" : "#dc2626";
  return (
    <svg width={w} height={h} className="shrink-0">
      <polyline fill="none" stroke={stroke} strokeWidth="1.5" points={pts} aria-hidden />
    </svg>
  );
}

export function MarketCard({ m }: { m: MarketSummary }) {
  const positive = m.change24hPct >= 0;
  const href = `/markets/${m.symbol}`;
  return (
    <Link
      href={href}
      className="flex flex-col rounded-xl border border-border bg-card p-4 shadow-sm transition hover:border-accent/40"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-sm font-semibold text-foreground">{m.name}</div>
          <div className="text-xs text-muted">
            {m.symbol} · {m.tier}
          </div>
        </div>
        <span className="rounded-full bg-background px-2 py-0.5 text-xs font-medium text-muted">{m.tier}</span>
      </div>
      <div className="mt-3 flex items-end justify-between gap-2">
        <div>
          <div className="text-lg font-semibold tabular-nums">${m.priceUsd.toFixed(2)}</div>
          <div className={positive ? "text-sm text-green-600" : "text-sm text-red-600"}>
            {positive ? "+" : ""}
            {m.change24hPct.toFixed(2)}%
          </div>
        </div>
        <MiniSparkline values={m.sparkline} positive={positive} />
      </div>
      <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-muted">
        <div>
          <div>24h Vol</div>
          <div className="font-medium text-foreground">
            ${(m.volume24hUsd / 1e6).toFixed(2)}M
          </div>
        </div>
        <div>
          <div>OI</div>
          <div className="font-medium text-foreground">
            ${(m.openInterestUsd / 1e6).toFixed(2)}M
          </div>
        </div>
      </div>
      {m.platformsConfigured && m.platformsConfigured.length ? (
        <div className="mt-3 flex flex-wrap gap-1">
          {m.platformsConfigured.map((p) => (
            <span
              key={p}
              className="rounded-full bg-background px-1.5 py-0.5 text-[10px] font-medium uppercase text-muted ring-1 ring-border"
            >
              {p}
            </span>
          ))}
          <span
            className={`rounded-full px-1.5 py-0.5 text-[10px] font-semibold ${
              m.oracleStatus === "live"
                ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                : m.oracleStatus === "partial"
                  ? "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                  : "bg-zinc-500/15 text-zinc-700 dark:text-zinc-300"
            }`}
          >
            {m.platformsConfigured.length}/4 sources
          </span>
        </div>
      ) : null}
      {m.lastFreshSec != null && m.marketMode === "social_oracle" ? (
        <p className="mt-2 text-[10px] text-muted">Oracle {formatRelativeTime(m.lastFreshSec)}</p>
      ) : null}
    </Link>
  );
}
