"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Crown, Diamond, FlaskConical, TrendingUp, Zap } from "lucide-react";
import { apiGet } from "@/lib/api";
import type { MarketSummary } from "@/lib/types";
import { MarketCard } from "@/components/MarketCard";
import { MarketTable } from "@/components/MarketTable";

const TIERS = ["All", "Icon", "Prime", "Breakout", "Rising", "Experimental"] as const;

const tierIcon: Record<string, React.ReactNode> = {
  Icon: <Crown className="h-3.5 w-3.5" />,
  Prime: <Diamond className="h-3.5 w-3.5" />,
  Breakout: <Zap className="h-3.5 w-3.5" />,
  Rising: <TrendingUp className="h-3.5 w-3.5" />,
  Experimental: <FlaskConical className="h-3.5 w-3.5" />,
};

export default function MarketsPage() {
  const [markets, setMarkets] = useState<MarketSummary[]>([]);
  const [tier, setTier] = useState<(typeof TIERS)[number]>("All");

  useEffect(() => {
    void (async () => {
      try {
        const data = await apiGet<{ markets: MarketSummary[] }>("/api/markets");
        setMarkets(data.markets);
      } catch {
        setMarkets([]);
      }
    })();
  }, []);

  const filtered = useMemo(() => {
    if (tier === "All") return markets;
    return markets.filter((m) => m.tier === tier);
  }, [markets, tier]);

  const hero = useMemo(() => markets.find((m) => m.symbol === "RAIN") || markets[0], [markets]);
  const grid = useMemo(() => filtered.filter((m) => m.symbol !== hero?.symbol), [filtered, hero]);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-foreground">Markets</h1>
        <p className="mt-1 text-sm text-muted">Trade creator popularity.</p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {TIERS.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTier(t)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold ${
                tier === t ? "border-accent bg-accent text-white" : "border-border bg-card text-foreground"
              }`}
            >
              {t !== "All" && tierIcon[t] ? <span className="opacity-90">{tierIcon[t]}</span> : null}
              {t}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            className="rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-muted"
            disabled
          >
            Watchlist
          </button>
          <button
            type="button"
            className="rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-muted"
            disabled
          >
            Filters
          </button>
        </div>
      </div>

      {hero ? (
        <section className="rounded-2xl border border-border bg-gradient-to-br from-card to-background p-6 shadow-sm">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <div className="text-xs font-medium text-accent">Trending now</div>
              <h2 className="mt-1 text-2xl font-bold text-foreground">{hero.name}</h2>
              <p className="text-sm text-muted">
                {hero.symbol} · {hero.tier}
              </p>
              <div className="mt-3 flex items-baseline gap-3">
                <span className="text-3xl font-semibold tabular-nums">${hero.priceUsd.toFixed(2)}</span>
                <span className={hero.change24hPct >= 0 ? "text-green-600" : "text-red-600"}>
                  {hero.change24hPct >= 0 ? "+" : ""}
                  {hero.change24hPct.toFixed(2)}%
                </span>
              </div>
            </div>
            <Link
              href={`/markets/${hero.symbol}`}
              className="inline-flex items-center justify-center rounded-xl bg-accent px-6 py-3 text-sm font-semibold text-white"
            >
              Trade {hero.symbol}
            </Link>
          </div>
        </section>
      ) : null}

      <section>
        <h3 className="mb-3 text-sm font-semibold text-foreground">All markets</h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {grid.map((m) => (
            <MarketCard key={m.symbol} m={m} />
          ))}
        </div>
      </section>

      <section>
        <div className="mb-3 flex gap-2 text-xs font-medium text-muted">
          <span className="rounded-full bg-accent/15 px-3 py-1 text-accent">All markets</span>
          <span className="cursor-not-allowed px-3 py-1 opacity-50">Top gainers</span>
          <span className="cursor-not-allowed px-3 py-1 opacity-50">Top losers</span>
          <span className="cursor-not-allowed px-3 py-1 opacity-50">Most active</span>
        </div>
        <MarketTable markets={filtered.length ? filtered : markets} />
      </section>
    </div>
  );
}
