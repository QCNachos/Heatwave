import Link from "next/link";
import { DocsBreadcrumb } from "@/components/docs/DocsBreadcrumb";

export default function HowItWorksPage() {
  return (
    <article>
      <DocsBreadcrumb
        items={[
          { href: "/docs", label: "Overview" },
          { href: "/docs/how-it-works", label: "How it works" },
        ]}
      />

      <h1 className="text-3xl font-bold tracking-tight">How it works</h1>
      <p className="mt-2 text-lg text-muted">
        From market discovery to vault execution, simulation clock, and how prices diverge on purpose.
      </p>

      <p className="mt-6 rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-sm leading-relaxed dark:border-amber-400/25 dark:bg-amber-400/10">
        <span className="font-semibold text-foreground">Paper mode:</span> wallet balance, margin, PnL, and fees are{" "}
        <strong className="text-foreground">simulated</strong>. The economics below describe the intended product model;
        this deployment does not custody real funds or execute on-chain trades unless you connect that layer yourself.
      </p>

      <h2 className="mt-12 text-xl font-semibold">Welcome to Heatwave</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Heatwave turns <strong className="text-foreground">creator popularity</strong> into a tradable index: an{" "}
        <strong className="text-foreground">oracle</strong> summarizes social and cross-platform signals into a fair
        anchor, while the <strong className="text-foreground">mark</strong> reflects how the vault-backed market is
        actually trading. Basis, funding, and skew exist so the mark can drift from the oracle — that tension is a
        feature, not a bug.
      </p>

      <h2 className="mt-10 text-xl font-semibold">How you use the app</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        From <strong className="text-foreground">Markets</strong> you browse creators and tiers. Open a market to see
        the chart, oracle vs mark, vault stats, recent fills, and the trade panel. Enter margin, pick leverage, and open
        a long or short; positions show up under <strong className="text-foreground">Open positions</strong> and in{" "}
        <strong className="text-foreground">Portfolio</strong>. Use the top bar <strong className="text-foreground">+1h</strong> /{" "}
        <strong className="text-foreground">+1d</strong> controls (where enabled) to advance the{" "}
        <strong className="text-foreground">simulation clock</strong> so marks and PnL move with the next bar of data.
      </p>

      <h2 className="mt-10 text-xl font-semibold">Vault mechanics (no order book)</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Execution is <strong className="text-foreground">via vault</strong>: there is no bid ladder or depth book in
        the UI. Instead you see liquidity, utilization, long/short skew, insurance fund context, and recent trades.
        Opening a position consumes margin from your paper wallet; closing settles against the current mark with the
        configured fee model.
      </p>
      <ul className="mt-4 list-inside list-disc space-y-2 text-sm text-muted">
        <li>
          <strong className="text-foreground">Oracle price</strong> — fair value from the social oracle pipeline (CSV
          in local MVP for supported markets).
        </li>
        <li>
          <strong className="text-foreground">Mark price</strong> — tradable close from OHLC; used for charts and PnL
          refresh when the sim advances.
        </li>
        <li>
          <strong className="text-foreground">Basis & funding</strong> — pull the mark toward the oracle and penalize
          one-sided risk; exact accrual rules evolve by phase.
        </li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold">Simulation vs live targets</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        <strong className="text-foreground">Clavicular (CLAV)</strong> is the reference <strong className="text-foreground">simulation</strong>{" "}
        market: hourly bars and oracle fields load from the bundled dataset, and the clock drives which bar is
        &quot;now&quot;. Other creators may appear in discovery as <strong className="text-foreground">static cards</strong> until their
        oracle feed and vault are wired. Check repo README for env vars and data paths as you add markets.
      </p>

      <div className="mt-12 border-t border-border pt-8">
        <Link
          href="/docs/simulation"
          className="inline-flex items-center gap-1 text-sm font-semibold text-accent hover:underline"
        >
          Next: Simulation clock
        </Link>
      </div>
    </article>
  );
}
