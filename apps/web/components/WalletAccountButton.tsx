"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { getAccessToken, usePrivy } from "@privy-io/react-auth";
import { useExportWallet } from "@privy-io/react-auth/solana";
import { useEmbeddedSolanaWallet } from "@/hooks/useEmbeddedSolanaWallet";
import { isPrivyConfigured } from "@/lib/privy/config";
import { apiPost } from "@/lib/api";

function shortKey(value: string) {
  return `${value.slice(0, 4)}...${value.slice(-4)}`;
}

export function WalletAccountButton() {
  if (!isPrivyConfigured()) {
    return (
      <span className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-800 dark:text-amber-200">
        Set NEXT_PUBLIC_PRIVY_APP_ID
      </span>
    );
  }
  return <WalletAccountButtonInner />;
}

function WalletAccountButtonInner() {
  const { ready, authenticated, login, logout, user } = usePrivy();
  const { exportWallet } = useExportWallet();
  const { address, ready: walletReady } = useEmbeddedSolanaWallet();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const syncedRef = useRef<string | null>(null);

  const syncSession = useCallback(async () => {
    if (!authenticated || !address) return;
    const token = await getAccessToken();
    if (!token) return;
    const key = `${user?.id}:${address}`;
    if (syncedRef.current === key) return;
    try {
      await apiPost(
        "/api/auth/session",
        { walletAddress: address },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      syncedRef.current = key;
    } catch {
      /* best-effort */
    }
  }, [authenticated, address, user?.id]);

  useEffect(() => {
    void syncSession();
  }, [syncSession]);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, []);

  if (!ready) {
    return (
      <button
        type="button"
        disabled
        className="rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-muted"
      >
        Loading…
      </button>
    );
  }

  if (!authenticated) {
    return (
      <button
        type="button"
        onClick={() => login()}
        className="rounded-lg border border-border bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:opacity-90"
      >
        Sign in
      </button>
    );
  }

  const label =
    address && walletReady ? shortKey(address) : user?.email?.address ? user.email.address : "Account";

  return (
    <div ref={menuRef} className="relative">
      <button
        type="button"
        onClick={() => setMenuOpen((o) => !o)}
        className="rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-foreground hover:bg-background"
        title={address ?? "Embedded Solana wallet"}
      >
        {label}
      </button>
      {menuOpen ? (
        <div
          className="absolute right-0 z-50 mt-2 min-w-[12rem] rounded-lg border border-border bg-card py-1 shadow-lg"
          role="menu"
        >
          {address ? (
            <p className="border-b border-border px-3 py-2 font-mono text-[10px] text-muted">{address}</p>
          ) : null}
          {address ? (
            <button
              type="button"
              role="menuitem"
              className="block w-full px-3 py-2 text-left text-xs hover:bg-background"
              onClick={() => {
                setMenuOpen(false);
                void exportWallet({ address });
              }}
            >
              Export private key
            </button>
          ) : null}
          <button
            type="button"
            role="menuitem"
            className="block w-full px-3 py-2 text-left text-xs text-red-600 hover:bg-background"
            onClick={() => {
              setMenuOpen(false);
              syncedRef.current = null;
              void logout();
            }}
          >
            Sign out
          </button>
        </div>
      ) : null}
    </div>
  );
}
