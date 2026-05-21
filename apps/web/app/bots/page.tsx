"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import type { BotSummary } from "@/lib/types";

function shortKey(value: string) {
  return value.length > 12 ? `${value.slice(0, 4)}…${value.slice(-4)}` : value;
}

export default function BotsPage() {
  const [bots, setBots] = useState<BotSummary[]>([]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await apiGet<{ bots: BotSummary[] }>("/api/bots");
        if (!cancelled) setBots(res.bots || []);
      } catch {
        if (!cancelled) setBots([]);
      }
    };
    void load();
    const id = window.setInterval(() => void load(), 15_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-foreground">Bot traders</h1>
        <p className="mt-1 text-sm text-muted">Local strategy floor trading RAIN against oracle/funding/momentum signals.</p>
      </div>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {bots.map((bot) => {
          const equity = bot.latestEquity?.equityUsd ?? 0;
          const latestTrade = bot.latestTrade;
          return (
            <article key={bot.id} className="rounded-xl border border-border bg-card p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="font-semibold text-foreground">{bot.name}</h2>
                  <p className="text-xs text-muted">{bot.strategy}</p>
                </div>
                <span className="rounded-full bg-background px-2 py-0.5 text-xs font-medium text-muted">
                  {shortKey(bot.pubkey)}
                </span>
              </div>
              <dl className="mt-4 grid grid-cols-3 gap-3 text-xs">
                <div>
                  <dt className="text-muted">Equity</dt>
                  <dd className="font-semibold text-foreground">${equity.toFixed(2)}</dd>
                </div>
                <div>
                  <dt className="text-muted">Trades</dt>
                  <dd className="font-semibold text-foreground">{bot.tradeCount}</dd>
                </div>
                <div>
                  <dt className="text-muted">Win rate</dt>
                  <dd className="font-semibold text-foreground">{Math.round(bot.winRate * 100)}%</dd>
                </div>
              </dl>
              <div className="mt-4 rounded-lg bg-background p-3 text-xs">
                {latestTrade ? (
                  <>
                    <div className="font-medium text-foreground">
                      Last: {latestTrade.action} {latestTrade.side ?? ""} @ ${latestTrade.priceUsd.toFixed(2)}
                    </div>
                    <div className="mt-1 text-muted">{new Date(latestTrade.createdAt).toLocaleString()}</div>
                  </>
                ) : (
                  <div className="text-muted">No fills yet.</div>
                )}
              </div>
            </article>
          );
        })}
      </section>

      {!bots.length ? (
        <div className="rounded-xl border border-border bg-card p-6 text-sm text-muted">
          No bot rows yet. Run <code className="text-foreground">bottraders bootstrap-local</code>, then{" "}
          <code className="text-foreground">bottraders run</code>.
        </div>
      ) : null}
    </div>
  );
}
