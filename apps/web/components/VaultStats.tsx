"use client";

import type { MarketDetail } from "@/lib/types";

export function VaultStats({ detail }: { detail: MarketDetail }) {
  const v = detail.vault;
  if (!v) return null;
  const longPct = v.longShortSkewPct;
  const shortPct = 100 - longPct;
  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <h3 className="text-sm font-semibold text-foreground">Vault stats</h3>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Stat label="Vault TVL" value={`$${(v.vaultTvlUsd / 1e6).toFixed(2)}M`} />
        <Stat label="Available liquidity" value={`$${(v.availableLiquidityUsd / 1e6).toFixed(2)}M`} />
        <Stat label="Insurance fund" value={`$${(v.insuranceFundUsd / 1e6).toFixed(2)}M`} />
        <Stat label="Max open interest" value={`$${(v.maxOpenInterestUsd / 1e6).toFixed(2)}M`} />
        <Stat label="Utilization" value={`${v.utilizationPct.toFixed(1)}%`} />
        <div>
          <div className="text-xs text-muted">Long / short skew</div>
          <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-background">
            <div className="h-full bg-green-600" style={{ width: `${longPct}%` }} />
          </div>
          <div className="mt-1 text-xs tabular-nums text-muted">
            {longPct.toFixed(0)}% long · {shortPct.toFixed(0)}% short
          </div>
        </div>
      </div>
      <div className="mt-4 grid gap-2 border-t border-border pt-4 text-xs text-muted sm:grid-cols-3">
        <div>
          Oracle{" "}
          <span className="font-medium text-foreground">
            ${detail.oraclePriceUsd != null ? detail.oraclePriceUsd.toFixed(2) : "—"}
          </span>
        </div>
        <div>
          Mark{" "}
          <span className="font-medium text-foreground">
            ${detail.markPriceUsd != null ? detail.markPriceUsd.toFixed(2) : "—"}
          </span>
        </div>
        <div>
          Funding (8h){" "}
          <span className="font-medium text-foreground">
            {detail.fundingRate8h != null ? `${(detail.fundingRate8h * 100).toFixed(4)}%` : "—"}
          </span>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs text-muted">{label}</div>
      <div className="text-sm font-semibold tabular-nums text-foreground">{value}</div>
    </div>
  );
}
