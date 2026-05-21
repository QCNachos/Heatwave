"use client";

import { solanaRpcEndpoint } from "@/lib/solana/rpc";

const DEVNET_USDC_MINT = "Gh9ZwEmdLJ8DscKNTkTqPbNwLNNBjuSzaG9Vp2KGtKJr";

export function DevnetFundsPanel() {
  const rpc = solanaRpcEndpoint();

  return (
    <section className="rounded-xl border border-dashed border-border bg-card/50 p-4 text-sm">
      <h3 className="font-semibold text-foreground">Devnet funds</h3>
      <p className="mt-1 text-xs text-muted">
        Embedded wallet needs devnet SOL (fees) and devnet USDC (margin). This app does not custody mainnet funds.
      </p>
      <ul className="mt-3 list-inside list-disc space-y-1 text-xs text-muted">
        <li>
          <a
            href="https://faucet.solana.com/"
            target="_blank"
            rel="noreferrer noopener"
            className="font-medium text-accent underline"
          >
            Solana faucet
          </a>{" "}
          — airdrop SOL to your embedded wallet address
        </li>
        <li>
          Devnet USDC mint:{" "}
          <code className="rounded bg-background px-1 py-0.5 text-[10px]">{DEVNET_USDC_MINT}</code> — create ATA and
          mint via SPL CLI or a devnet USDC faucet
        </li>
        <li>
          RPC: <code className="rounded bg-background px-1 py-0.5 text-[10px]">{rpc}</code>
        </li>
      </ul>
    </section>
  );
}
