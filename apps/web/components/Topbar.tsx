"use client";

import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";
import { ThemeToggle } from "./ThemeToggle";
import { WalletAccountButton } from "./WalletAccountButton";

type Props = {
  onSimTick?: () => void;
};

export function Topbar({ onSimTick }: Props) {
  const [balance, setBalance] = useState<number | null>(null);

  const refresh = useCallback(async () => {
    try {
      const p = await apiGet<{ balanceUsd: number }>("/api/portfolio");
      setBalance(p.balanceUsd);
    } catch {
      setBalance(null);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const onTick = () => void refresh();
    window.addEventListener("hw-sim-tick", onTick);
    return () => window.removeEventListener("hw-sim-tick", onTick);
  }, [refresh]);

  const advanceHour = async () => {
    await apiPost("/api/sim/advance-hour");
    await refresh();
    onSimTick?.();
  };

  const advanceDay = async () => {
    await apiPost("/api/sim/advance-day");
    await refresh();
    onSimTick?.();
  };

  return (
    <header className="flex h-14 items-center gap-4 border-b border-border bg-background px-6">
      <div className="relative flex flex-1 items-center">
        <Search className="pointer-events-none absolute left-3 h-4 w-4 text-muted" />
        <input
          type="search"
          placeholder="Search creators or markets..."
          className="w-full max-w-xl rounded-lg border border-border bg-card py-2 pl-10 pr-20 text-sm outline-none ring-accent focus:ring-2"
        />
        <kbd className="pointer-events-none absolute right-3 hidden rounded border border-border bg-background px-1.5 text-xs text-muted sm:inline">
          ⌘K
        </kbd>
      </div>
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => void advanceHour()}
          className="rounded-lg border border-border px-2 py-1 text-xs font-medium text-foreground hover:bg-card"
        >
          +1h
        </button>
        <button
          type="button"
          onClick={() => void advanceDay()}
          className="rounded-lg border border-border px-2 py-1 text-xs font-medium text-foreground hover:bg-card"
        >
          +1d
        </button>
        <WalletAccountButton />
        <ThemeToggle />
        <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-1.5 text-sm">
          <span className="text-muted">Wallet</span>
          <span className="font-semibold tabular-nums">
            {balance == null ? "—" : `$${balance.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
          </span>
        </div>
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-accent text-sm font-semibold text-white">
          JD
        </div>
      </div>
    </header>
  );
}
