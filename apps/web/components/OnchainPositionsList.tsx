"use client";

import { useCallback, useEffect, useState } from "react";
import { usePrivy } from "@privy-io/react-auth";
import { apiGet } from "@/lib/api";
import { useEmbeddedSolanaWallet } from "@/hooks/useEmbeddedSolanaWallet";
import { isPrivyConfigured } from "@/lib/privy/config";
import { closeOnchainPosition, type OnchainAddresses } from "@/lib/onchainPerp";
import { fetchOpenOnchainPositions, type OnchainPositionRow } from "@/lib/onchainPositions";
import { formatSolanaTxError } from "@/lib/solana/errors";
import { explorerClusterQuery } from "@/lib/solana/rpc";

export function OnchainPositionsList() {
  if (!isPrivyConfigured()) return null;
  return <OnchainPositionsListInner />;
}

function OnchainPositionsListInner() {
  const { authenticated, login } = usePrivy();
  const { walletAdapter, address } = useEmbeddedSolanaWallet();
  const [rows, setRows] = useState<OnchainPositionRow[]>([]);
  const [addresses, setAddresses] = useState<OnchainAddresses | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!walletAdapter || !authenticated) {
      setRows([]);
      return;
    }
    try {
      const addr = await apiGet<OnchainAddresses>("/api/onchain/RAIN/addresses");
      setAddresses(addr);
      const open = await fetchOpenOnchainPositions(walletAdapter, addr);
      setRows(open);
      setError(null);
    } catch (exc) {
      setRows([]);
      setError(exc instanceof Error ? exc.message : String(exc));
    }
  }, [walletAdapter, authenticated]);

  useEffect(() => {
    void load();
  }, [load]);

  const closeOne = async (pubkey: string) => {
    if (!walletAdapter || !addresses) return;
    setBusy(pubkey);
    setError(null);
    try {
      await closeOnchainPosition({ wallet: walletAdapter, addresses, positionPubkey: pubkey });
      await load();
    } catch (exc) {
      setError(formatSolanaTxError(exc));
    } finally {
      setBusy(null);
    }
  };

  if (!authenticated) {
    return (
      <section className="rounded-xl border border-border bg-card p-4 text-sm">
        <p className="font-semibold text-foreground">On-chain positions (RAIN)</p>
        <p className="mt-2 text-muted">Sign in to view embedded-wallet perp positions.</p>
        <button type="button" onClick={() => login()} className="mt-3 text-xs font-semibold text-accent underline">
          Sign in
        </button>
      </section>
    );
  }

  const clusterQ = explorerClusterQuery(addresses?.cluster);

  return (
    <section className="rounded-xl border border-border bg-card p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-foreground">On-chain positions (RAIN)</h2>
        <button type="button" onClick={() => void load()} className="text-xs text-accent underline">
          Refresh
        </button>
      </div>
      {address ? <p className="mt-1 font-mono text-[10px] text-muted">{address}</p> : null}
      {error ? <p className="mt-2 text-xs text-red-600">{error}</p> : null}
      {!rows.length ? (
        <p className="mt-3 text-sm text-muted">No open on-chain positions.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {rows.map((row) => (
            <li key={row.pubkey} className="rounded-lg border border-border bg-background p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold capitalize text-foreground">{row.side}</span>
                <span className="text-muted">{row.leverage}x · ${row.marginUsdc.toFixed(2)} margin</span>
              </div>
              <p className="mt-1 text-muted">Entry ${row.entryPriceUsd.toFixed(4)}</p>
              <p className="mt-1 truncate font-mono text-[10px] text-muted" title={row.pubkey}>
                {row.pubkey}
              </p>
              <div className="mt-2 flex gap-2">
                <a
                  href={`https://explorer.solana.com/address/${row.pubkey}${clusterQ}`}
                  target="_blank"
                  rel="noreferrer noopener"
                  className="text-accent underline"
                >
                  Explorer
                </a>
                <button
                  type="button"
                  disabled={busy === row.pubkey}
                  onClick={() => void closeOne(row.pubkey)}
                  className="font-semibold text-red-600 disabled:opacity-50"
                >
                  {busy === row.pubkey ? "Closing…" : "Close"}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
