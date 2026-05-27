"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { apiPost } from "@/lib/api";
import type { MarketDetail, TradePreview } from "@/lib/types";

type Props = {
  symbol: string;
  detail: MarketDetail;
  onTraded?: () => void;
};

const LEVS = [1, 2, 5, 10];

export function TradePanel({ symbol, detail, onTraded }: Props) {
  const [side, setSide] = useState<"long" | "short">("long");
  const [leverage, setLeverage] = useState(5);
  const [orderTab, setOrderTab] = useState<"market" | "limit">("market");
  const [margin, setMargin] = useState("1000");
  const [preview, setPreview] = useState<TradePreview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const marginNum = useMemo(() => {
    const n = parseFloat(margin.replace(",", "."));
    return Number.isFinite(n) ? n : 0;
  }, [margin]);
  const openingRef = useRef(false);

  const mode = detail.marketMode;

  const loadPreview = useCallback(async () => {
    if (!marginNum || symbol !== "CLAV") {
      setPreview(null);
      return;
    }
    try {
      const p = await apiPost<TradePreview>("/api/trade/preview", {
        marketSymbol: symbol,
        side,
        marginUsd: marginNum,
        leverage,
      });
      setPreview(p);
    } catch {
      setPreview(null);
    }
  }, [marginNum, side, leverage, symbol]);

  useEffect(() => {
    void loadPreview();
  }, [loadPreview]);

  const open = async () => {
    if (openingRef.current || loading) return;
    openingRef.current = true;
    setError(null);
    setLoading(true);
    try {
      await apiPost("/api/trade/open", {
        marketSymbol: symbol,
        side,
        marginUsd: marginNum,
        leverage,
        orderType: "market",
      });
      onTraded?.();
      if (typeof window !== "undefined") {
        window.dispatchEvent(new Event("hw-sim-tick"));
      }
      await loadPreview();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Trade failed");
    } finally {
      openingRef.current = false;
      setLoading(false);
    }
  };

  if (mode === "social_oracle" && !detail.oracleConfigured) {
    return (
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-foreground">
        <p className="font-semibold text-amber-800 dark:text-amber-200">Sophie Rain · social oracle</p>
        <p className="mt-2 text-muted">{detail.message}</p>
        <p className="mt-2 text-xs text-muted">
          Free live path: Instagram Graph when configured; X adapter activates only when an X bearer token exists.
        </p>
      </div>
    );
  }

  if (mode === "social_oracle" && detail.oracleConfigured) {
    return (
      <div className="rounded-xl border border-border bg-card p-4 text-sm text-muted">
        <p className="font-medium text-foreground">Social oracle loaded</p>
        <p className="mt-2">
          Live oracle / chart is active. <strong className="text-foreground">RAIN</strong> perps settle on-chain via your embedded
          wallet (sign in from the header). Use <strong className="text-foreground">CLAV</strong> for paper vault trades.
        </p>
        {detail.snapshotNote ? <p className="mt-2 text-xs">{detail.snapshotNote}</p> : null}
      </div>
    );
  }

  if (mode === "pyth_test") {
    return (
      <div className="rounded-xl border border-border bg-card p-4 text-sm text-muted">
        <p className="font-medium text-foreground">Kai Cenat · Pyth test harness</p>
        <p className="mt-2">
          Prices mirror <strong className="text-foreground">SOL/USD</strong> via Hermes + CoinGecko history (scaled to a
          demo index). Solana wallet + on-chain program integration comes next — vault trades remain on{" "}
          <strong className="text-foreground">CLAV</strong> simulation for now.
        </p>
        {detail.pyth && typeof detail.pyth === "object" && "solUsd" in detail.pyth ? (
          <p className="mt-2 text-xs tabular-nums">
            SOL/USD ref: ${Number((detail.pyth as { solUsd?: number }).solUsd).toFixed(2)}
          </p>
        ) : null}
      </div>
    );
  }

  if (symbol !== "CLAV") {
    return (
      <div className="rounded-xl border border-border bg-card p-4 text-sm text-muted">
        Vault execution is enabled only on <strong className="text-foreground">CLAV</strong> (simulation) in this build.
      </div>
    );
  }

  const mark = detail.markPriceUsd ?? 0;

  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <p className="mb-3 text-xs text-muted">
        Mark <span className="font-semibold text-foreground">${mark.toFixed(2)}</span>
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setSide("long")}
          className={`flex-1 rounded-lg py-2 text-sm font-semibold ${
            side === "long" ? "bg-accent text-white" : "bg-background text-foreground"
          }`}
        >
          Long
        </button>
        <button
          type="button"
          onClick={() => setSide("short")}
          className={`flex-1 rounded-lg py-2 text-sm font-semibold ${
            side === "short" ? "bg-red-600 text-white" : "bg-background text-foreground"
          }`}
        >
          Short
        </button>
      </div>

      <div className="mt-4">
        <div className="text-xs font-medium text-muted">Leverage</div>
        <div className="mt-2 flex flex-wrap gap-2">
          {LEVS.map((l) => (
            <button
              key={l}
              type="button"
              onClick={() => setLeverage(l)}
              className={`rounded-lg border px-3 py-1 text-xs font-semibold ${
                leverage === l ? "border-accent bg-accent/10 text-accent" : "border-border text-foreground"
              }`}
            >
              {l}x
            </button>
          ))}
        </div>
      </div>

      <div className="mt-4 flex gap-2 text-xs">
        <button
          type="button"
          onClick={() => setOrderTab("market")}
          className={`flex-1 rounded-lg py-2 font-semibold ${
            orderTab === "market" ? "bg-background text-foreground ring-1 ring-border" : "text-muted"
          }`}
        >
          Market
        </button>
        <button
          type="button"
          disabled
          title="Limit orders not enabled in MVP"
          className="flex-1 cursor-not-allowed rounded-lg py-2 font-semibold text-muted opacity-60"
        >
          Limit
        </button>
      </div>

      <label className="mt-4 block text-xs font-medium text-muted">
        Margin (USDC)
        <input
          value={margin}
          onChange={(e) => setMargin(e.target.value)}
          className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground outline-none ring-accent focus:ring-2"
        />
      </label>

      {preview && (
        <dl className="mt-4 space-y-1 text-xs text-muted">
          <div className="flex justify-between">
            <dt>Execution</dt>
            <dd className="text-foreground">{preview.viaVault ? "Via vault" : "—"}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Est. slippage</dt>
            <dd className="text-foreground">{preview.estSlippagePct}%</dd>
          </div>
          <div className="flex justify-between">
            <dt>Oracle basis</dt>
            <dd className="text-foreground">{(preview.oracleBasis * 100).toFixed(3)}%</dd>
          </div>
          <div className="flex justify-between">
            <dt>Vault impact</dt>
            <dd className="text-foreground">{preview.vaultImpactPct.toFixed(3)}%</dd>
          </div>
          <div className="flex justify-between">
            <dt>Est. liquidation</dt>
            <dd className="text-foreground">${preview.liquidationPriceUsd.toFixed(2)}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Fees (est.)</dt>
            <dd className="text-foreground">${preview.estFeesUsd.toFixed(2)}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Size (contracts)</dt>
            <dd className="text-foreground">{preview.sizeContracts.toFixed(4)}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Entry (est.)</dt>
            <dd className="text-foreground">${preview.executionPriceUsd.toFixed(2)}</dd>
          </div>
          <div className="flex justify-between">
            <dt>Funding (8h)</dt>
            <dd className="text-foreground">{(preview.fundingRate8h * 100).toFixed(4)}%</dd>
          </div>
        </dl>
      )}

      {error ? <p className="mt-2 text-xs text-red-600">{error}</p> : null}

      <button
        type="button"
        disabled={loading || marginNum <= 0 || orderTab !== "market"}
        onClick={() => void open()}
        className={`mt-4 w-full rounded-xl py-3 text-sm font-semibold text-white disabled:opacity-50 ${
          side === "long" ? "bg-accent" : "bg-red-600"
        }`}
      >
        {loading ? "…" : side === "long" ? "Open long" : "Open short"}
      </button>

      <p className="mt-2 text-xs text-muted">Stop loss / take profit — coming later.</p>
    </div>
  );
}
