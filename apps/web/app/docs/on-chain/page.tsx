import Link from "next/link";
import { DocsBreadcrumb } from "@/components/docs/DocsBreadcrumb";

export default function OnChainDocPage() {
  return (
    <article>
      <DocsBreadcrumb
        items={[
          { href: "/docs", label: "Overview" },
          { href: "/docs/how-it-works", label: "How it works" },
          { href: "/docs/on-chain", label: "Solana program" },
        ]}
      />

      <h1 className="text-3xl font-bold tracking-tight">Solana program (Rust)</h1>
      <p className="mt-2 text-lg text-muted">
        Anchor workspace for on-chain oracle prices and USDC-collateralized perps. RAIN trades settle on devnet via
        embedded wallets (Privy).
      </p>

      <h2 className="mt-10 text-xl font-semibold">What ships today</h2>
      <ul className="mt-3 list-inside list-disc space-y-2 text-sm text-muted">
        <li>
          <strong className="text-foreground">OraclePrice</strong> — single-publisher social oracle snapshots on-chain.
        </li>
        <li>
          <strong className="text-foreground">Perp market</strong> — <code className="text-xs">open_position</code>,{" "}
          <code className="text-xs">close_position</code>, <code className="text-xs">liquidate_position</code> for RAIN.
        </li>
        <li>
          <strong className="text-foreground">Auth</strong> — Privy embedded Solana wallet + optional private-key export.
        </li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold">Devnet bootstrap</h2>
      <pre className="mt-3 overflow-x-auto rounded-lg border border-border bg-background p-4 text-xs text-foreground">
        {`cd solana && anchor build && anchor deploy --provider.cluster devnet
export HEATWAVE_PROGRAM_ID=<deployed_id>
python scripts/init_rain_devnet.py`}
      </pre>

      <p className="mt-4 text-sm text-muted">
        See <code className="text-xs">solana/README.md</code> and <code className="text-xs">apps/api/.env.example</code>{" "}
        for publisher env vars.
      </p>

      <div className="mt-12 border-t border-border pt-8">
        <Link href="/docs/vault-model" className="text-sm font-semibold text-accent hover:underline">
          Previous: Vault model
        </Link>
      </div>
    </article>
  );
}
