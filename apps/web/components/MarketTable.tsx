"use client";

import Link from "next/link";
import type { MarketSummary } from "@/lib/types";

export function MarketTable({ markets }: { markets: MarketSummary[] }) {
  return (
    <div className="overflow-hidden rounded-xl border border-border bg-card">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-border bg-background text-xs uppercase text-muted">
          <tr>
            <th className="px-4 py-3">#</th>
            <th className="px-4 py-3">Market</th>
            <th className="px-4 py-3">Price</th>
            <th className="px-4 py-3">24h %</th>
            <th className="px-4 py-3">Volume</th>
            <th className="px-4 py-3">OI</th>
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody>
          {markets.map((m, i) => {
            const positive = m.change24hPct >= 0;
            return (
              <tr key={m.symbol} className="border-b border-border last:border-0 hover:bg-background">
                <td className="px-4 py-3 text-muted">{i + 1}</td>
                <td className="px-4 py-3">
                  <Link href={`/markets/${m.symbol}`} className="font-medium text-foreground hover:text-accent">
                    {m.name}{" "}
                    <span className="text-muted">
                      ({m.symbol}) · {m.tier}
                    </span>
                  </Link>
                </td>
                <td className="px-4 py-3 tabular-nums">${m.priceUsd.toFixed(2)}</td>
                <td className={`px-4 py-3 tabular-nums ${positive ? "text-green-600" : "text-red-600"}`}>
                  {positive ? "+" : ""}
                  {m.change24hPct.toFixed(2)}%
                </td>
                <td className="px-4 py-3 text-muted">${(m.volume24hUsd / 1e6).toFixed(2)}M</td>
                <td className="px-4 py-3 text-muted">${(m.openInterestUsd / 1e6).toFixed(2)}M</td>
                <td className="px-4 py-3 text-right">
                  <Link
                    href={`/markets/${m.symbol}`}
                    className="inline-flex rounded-lg bg-accent px-3 py-1 text-xs font-semibold text-white"
                  >
                    Trade
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
