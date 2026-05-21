"use client";

import { useEffect, useState } from "react";
import { apiGet } from "@/lib/api";
import type { PortfolioResponse } from "@/lib/types";
import { OpenPositions } from "@/components/OpenPositions";
import { OnchainPositionsList } from "@/components/OnchainPositionsList";
import { DevnetFundsPanel } from "@/components/DevnetFundsPanel";
import { LoadingSpinner } from "@/components/LoadingSpinner";

export default function PortfolioPage() {
  const [data, setData] = useState<PortfolioResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    setLoading(true);
    try {
      setData(await apiGet<PortfolioResponse>("/api/portfolio"));
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  if (loading && !data) {
    return <LoadingSpinner label="Loading portfolio…" className="py-8" />;
  }

  const open = data?.positions.filter((p) => p.status === "open") ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Portfolio</h1>
        <p className="mt-1 text-sm text-muted">
          Paper CLAV vault (demo) + embedded-wallet RAIN positions on devnet.
        </p>
        {data ? (
          <p className="mt-2 text-sm text-muted">
            Paper cash:{" "}
            <span className="font-semibold tabular-nums text-foreground">
              ${data.balanceUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </span>
          </p>
        ) : null}
      </div>

      <DevnetFundsPanel />
      <OnchainPositionsList />

      {data ? (
        <section>
          <h2 className="mb-3 text-sm font-semibold text-foreground">Paper positions (CLAV)</h2>
          <OpenPositions positions={open} onChanged={() => void refresh()} />
        </section>
      ) : null}
    </div>
  );
}
