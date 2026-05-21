import Link from "next/link";
import { DocsBreadcrumb } from "@/components/docs/DocsBreadcrumb";

export default function VaultModelDocPage() {
  return (
    <article>
      <DocsBreadcrumb
        items={[
          { href: "/docs", label: "Overview" },
          { href: "/docs/how-it-works", label: "How it works" },
          { href: "/docs/simulation", label: "Simulation" },
          { href: "/docs/vault-model", label: "Vault model" },
        ]}
      />

      <h1 className="text-3xl font-bold tracking-tight">Vault model</h1>
      <p className="mt-2 text-lg text-muted">Liquidity, skew, utilization — without an order book surface.</p>

      <h2 className="mt-10 text-xl font-semibold">What the vault represents</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        The vault is the <strong className="text-foreground">counterparty pool</strong> for perp-style exposure. TVL,
        available liquidity, max open interest, and long/short open interest describe how stretched the pool is.
        Trades update skew and utilization in the MVP backend so the UI matches the protocol story.
      </p>

      <h2 className="mt-10 text-xl font-semibold">Execution preview</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        The trade panel shows <strong className="text-foreground">execution via vault</strong>, estimated impact, basis,
        and liquidation estimates from the isolated-margin style formulas configured for local mode. Replace these
        modules when you graduate to production risk engines and on-chain settlement.
      </p>

      <div className="mt-12 border-t border-border pt-8">
        <Link href="/docs" className="text-sm font-semibold text-accent hover:underline">
          Back to overview
        </Link>
      </div>
    </article>
  );
}
