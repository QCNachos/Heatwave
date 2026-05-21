"use client";

import { apiPost } from "@/lib/api";
import type { Position } from "@/lib/types";

type Props = {
  positions: Position[];
  onChanged?: () => void;
};

export function OpenPositions({ positions, onChanged }: Props) {
  const closeOne = async (id: string) => {
    await apiPost("/api/trade/close", { positionId: id });
    onChanged?.();
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event("hw-sim-tick"));
    }
  };

  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <h3 className="text-sm font-semibold text-foreground">Open positions</h3>
      {!positions.length ? (
        <p className="mt-3 text-sm text-muted">No open positions.</p>
      ) : (
        <div className="mt-3 overflow-auto">
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead className="text-muted">
              <tr>
                <th className="py-2">Market</th>
                <th className="py-2">Side</th>
                <th className="py-2">Size</th>
                <th className="py-2">Entry</th>
                <th className="py-2">Mark</th>
                <th className="py-2">PnL</th>
                <th className="py-2">Lev</th>
                <th className="py-2">Margin</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody>
              {positions.map((p) => {
                const pnlPos = p.unrealizedPnlUsd >= 0;
                return (
                  <tr key={p.id} className="border-t border-border">
                    <td className="py-2 font-medium text-foreground">
                      {p.marketSymbol} <span className="text-muted">(Vault)</span>
                    </td>
                    <td className={p.side === "long" ? "text-green-600" : "text-red-600"}>{p.side}</td>
                    <td className="tabular-nums text-foreground">
                      ${p.notionalUsd.toLocaleString(undefined, { maximumFractionDigits: 0 })} (
                      {p.sizeContracts.toFixed(2)} {p.marketSymbol})
                    </td>
                    <td className="tabular-nums text-muted">${p.entryPriceUsd.toFixed(2)}</td>
                    <td className="tabular-nums text-muted">${p.markPriceUsd.toFixed(2)}</td>
                    <td className={pnlPos ? "text-green-600" : "text-red-600"}>
                      {pnlPos ? "+" : ""}${p.unrealizedPnlUsd.toFixed(2)} ({pnlPos ? "+" : ""}
                      {p.unrealizedPnlPct.toFixed(2)}%)
                    </td>
                    <td className="text-foreground">{p.leverage}x</td>
                    <td className="tabular-nums text-muted">${p.marginUsd.toFixed(2)}</td>
                    <td className="text-right">
                      <button
                        type="button"
                        onClick={() => void closeOne(p.id)}
                        className="rounded-lg border border-border px-2 py-1 text-xs font-medium hover:bg-background"
                      >
                        Close
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
