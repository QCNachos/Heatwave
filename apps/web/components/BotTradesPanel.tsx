"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import type { BotTrade } from "@/lib/types";

function fmtAge(iso: string) {
  const age = Math.max(0, Date.now() - new Date(iso).getTime());
  if (age < 60_000) return `${Math.round(age / 1000)}s ago`;
  if (age < 3_600_000) return `${Math.round(age / 60_000)}m ago`;
  return `${Math.round(age / 3_600_000)}h ago`;
}

type Props = {
  symbol: string;
};

export function BotTradesPanel({ symbol }: Props) {
  const [trades, setTrades] = useState<BotTrade[]>([]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await apiGet<{ trades: BotTrade[] }>(`/api/markets/${symbol}/bot-trades?limit=25`);
        if (!cancelled) setTrades(res.trades || []);
      } catch {
        if (!cancelled) setTrades([]);
      }
    };
    void load();
    const id = window.setInterval(() => void load(), 15_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [symbol]);

  return (
    <section className="rounded-xl border border-border bg-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-foreground">Bot trader tape</h3>
        <span className="text-xs text-muted">{trades.length} recent</span>
      </div>
      {trades.length ? (
        <div className="space-y-2">
          {trades.map((t) => (
            <div key={t.id} className="flex items-center justify-between gap-3 rounded-lg bg-background px-3 py-2 text-xs">
              <div>
                <div className="font-medium text-foreground">
                  Bot #{t.botId} · {t.action} {t.side ?? ""}
                </div>
                <div className="text-muted">
                  {fmtAge(t.createdAt)} · {t.positionPda.slice(0, 8)}…
                </div>
              </div>
              <div className="text-right">
                <div className="font-semibold tabular-nums text-foreground">${t.priceUsd.toFixed(2)}</div>
                <div className={t.pnlUsdc && t.pnlUsdc >= 0 ? "text-green-600" : "text-muted"}>
                  {t.pnlUsdc == null ? `${t.marginUsdc.toFixed(2)} USDC` : `${t.pnlUsdc >= 0 ? "+" : ""}${t.pnlUsdc.toFixed(2)} PnL`}
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-muted">No bot fills yet. Start `bottraders run` to wake market tape.</p>
      )}
    </section>
  );
}
