"use client";

import { useEffect, useMemo, useState } from "react";
import { usePrivy } from "@privy-io/react-auth";
import { apiGet } from "@/lib/api";
import { useEmbeddedSolanaWallet } from "@/hooks/useEmbeddedSolanaWallet";
import { isPrivyConfigured } from "@/lib/privy/config";
import { closeOnchainPosition, openOnchainPosition, type OnchainAddresses } from "@/lib/onchainPerp";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { formatSolanaTxError } from "@/lib/solana/errors";
import { explorerClusterQuery } from "@/lib/solana/rpc";
import type { MarketDetail } from "@/lib/types";

const LEVERAGE_OPTIONS = [
  { label: "1x", bps: 10_000 },
  { label: "2x", bps: 20_000 },
  { label: "3x", bps: 30_000 },
  { label: "5x", bps: 50_000 },
];

type Props = {
  symbol: string;
  detail: MarketDetail;
  onTraded?: () => void;
};

export function OnchainTradePanel(props: Props) {
  if (!isPrivyConfigured()) {
    return (
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm">
        <p className="font-semibold text-amber-800 dark:text-amber-200">Privy not configured</p>
        <p className="mt-2 text-muted">Set NEXT_PUBLIC_PRIVY_APP_ID to trade on-chain.</p>
      </div>
    );
  }
  return <OnchainTradePanelInner {...props} />;
}

function OnchainTradePanelInner({ symbol, detail, onTraded }: Props) {
  const { authenticated, login } = usePrivy();
  const { walletAdapter, address } = useEmbeddedSolanaWallet();

  const [side, setSide] = useState<"long" | "short">("long");
  const [leverageBps, setLeverageBps] = useState(20_000);
  const [margin, setMargin] = useState("100");
  const [closePda, setClosePda] = useState("");
  const [addresses, setAddresses] = useState<OnchainAddresses | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [lastTx, setLastTx] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const a = await apiGet<OnchainAddresses>(`/api/onchain/${symbol}/addresses`);
        if (!cancelled) {
          setAddresses(a);
          setLoadError(null);
        }
      } catch (exc) {
        if (!cancelled) {
          setLoadError(exc instanceof Error ? exc.message : String(exc));
          setAddresses(null);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [symbol]);

  const marginNum = useMemo(() => {
    const n = parseFloat(margin.replace(",", "."));
    return Number.isFinite(n) ? n : 0;
  }, [margin]);
  const explorerCluster = explorerClusterQuery(addresses?.cluster);

  const open = async () => {
    if (!addresses || !walletAdapter) return;
    if (!authenticated) {
      login();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const sig = await openOnchainPosition({
        wallet: walletAdapter,
        addresses,
        side,
        marginUsdc: marginNum,
        leverageBps,
      });
      setLastTx(sig);
      onTraded?.();
    } catch (exc) {
      setError(formatSolanaTxError(exc));
    } finally {
      setBusy(false);
    }
  };

  const close = async () => {
    if (!addresses || !closePda.trim() || !walletAdapter) return;
    if (!authenticated) {
      login();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const sig = await closeOnchainPosition({
        wallet: walletAdapter,
        addresses,
        positionPubkey: closePda.trim(),
      });
      setLastTx(sig);
      onTraded?.();
    } catch (exc) {
      setError(formatSolanaTxError(exc));
    } finally {
      setBusy(false);
    }
  };

  if (loadError) {
    return (
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm">
        <p className="font-semibold text-amber-800 dark:text-amber-200">On-chain perp not configured</p>
        <p className="mt-2 text-muted">
          Backend has not registered a Solana program id for {symbol}. Set <code>HEATWAVE_PROGRAM_ID</code> +{" "}
          <code>ONCHAIN_PUBLISHER_ENABLED=true</code> and run <code>initialize_market</code> +{" "}
          <code>initialize_oracle</code> + <code>initialize_perp</code> on devnet.
        </p>
        <p className="mt-2 text-xs text-muted">{loadError}</p>
      </div>
    );
  }

  if (!addresses) {
    return (
      <div className="rounded-xl border border-border bg-card p-4">
        <LoadingSpinner label="Loading on-chain market…" />
      </div>
    );
  }

  if (!authenticated) {
    return (
      <div className="rounded-xl border border-border bg-card p-4 text-sm">
        <p className="font-semibold text-foreground">Sign in to trade on-chain</p>
        <p className="mt-2 text-muted">Embedded Solana wallet is created on login (email or social).</p>
        <button
          type="button"
          onClick={() => login()}
          className="mt-4 w-full rounded-xl bg-accent py-3 text-sm font-semibold text-white"
        >
          Sign in
        </button>
      </div>
    );
  }

  const mark = detail.markPriceUsd ?? 0;

  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <div className="flex items-center justify-between text-xs">
        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 font-semibold text-emerald-700 dark:text-emerald-300">
          On-chain perp · {addresses.cluster}
        </span>
        <span className="text-muted">
          Mark <span className="font-semibold text-foreground">${mark.toFixed(2)}</span>
        </span>
      </div>
      {address ? (
        <p className="mt-2 font-mono text-[10px] text-muted" title={address}>
          Wallet {address.slice(0, 4)}…{address.slice(-4)}
        </p>
      ) : (
        <p className="mt-2 text-xs text-amber-600">Creating embedded wallet…</p>
      )}

      <div className="mt-3 flex gap-2">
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
          {LEVERAGE_OPTIONS.map((l) => (
            <button
              key={l.bps}
              type="button"
              onClick={() => setLeverageBps(l.bps)}
              className={`rounded-lg border px-3 py-1 text-xs font-semibold ${
                leverageBps === l.bps ? "border-accent bg-accent/10 text-accent" : "border-border text-foreground"
              }`}
            >
              {l.label}
            </button>
          ))}
        </div>
      </div>

      <label className="mt-4 block text-xs font-medium text-muted">
        Margin (devnet USDC, 6 dp)
        <input
          value={margin}
          onChange={(e) => setMargin(e.target.value)}
          className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground outline-none ring-accent focus:ring-2"
        />
      </label>

      <button
        type="button"
        disabled={busy || marginNum <= 0 || !walletAdapter}
        onClick={() => void open()}
        className={`mt-4 w-full rounded-xl py-3 text-sm font-semibold text-white disabled:opacity-50 ${
          side === "long" ? "bg-accent" : "bg-red-600"
        }`}
      >
        {busy ? "…" : `Open ${side} on-chain`}
      </button>

      <div className="mt-4 space-y-2 text-xs">
        <p className="font-medium text-foreground">Close existing position</p>
        <input
          value={closePda}
          onChange={(e) => setClosePda(e.target.value)}
          placeholder="Position PDA (or use Portfolio)"
          className="w-full rounded-lg border border-border bg-background px-3 py-2 text-foreground outline-none ring-accent focus:ring-2"
        />
        <button
          type="button"
          disabled={busy || !closePda.trim() || !walletAdapter}
          onClick={() => void close()}
          className="w-full rounded-xl border border-border bg-background py-2 font-semibold text-foreground disabled:opacity-50"
        >
          Close position
        </button>
      </div>

      {error ? <p className="mt-3 break-words text-xs text-red-600">{error}</p> : null}
      {lastTx ? (
        <p className="mt-3 text-xs text-muted">
          Last tx:{" "}
          <a
            href={`https://explorer.solana.com/tx/${lastTx}${explorerCluster}`}
            target="_blank"
            rel="noreferrer noopener"
            className="font-mono text-accent underline"
          >
            {lastTx.slice(0, 8)}…{lastTx.slice(-8)}
          </a>
        </p>
      ) : null}

      <details className="mt-3 text-xs text-muted">
        <summary className="cursor-pointer">Program addresses</summary>
        <dl className="mt-2 space-y-1 font-mono">
          <div>program: {addresses.programId}</div>
          <div>market: {addresses.marketPda}</div>
          <div>perp: {addresses.perpPda}</div>
          <div>oracle: {addresses.oraclePda}</div>
          <div>collateral mint: {addresses.collateralMint}</div>
        </dl>
      </details>
    </div>
  );
}
