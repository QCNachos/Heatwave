import Link from "next/link";
import { DocsBreadcrumb } from "@/components/docs/DocsBreadcrumb";

export default function DocsOverviewPage() {
  return (
    <article>
      <DocsBreadcrumb items={[{ href: "/docs", label: "Overview" }]} />

      <h1 className="text-3xl font-bold tracking-tight">Platform overview</h1>
      <p className="mt-2 text-lg text-muted">Creator popularity markets, vault liquidity, and oracle-anchored pricing.</p>

      <p className="mt-6 rounded-lg border border-border bg-card p-4 text-sm leading-relaxed">
        <span className="font-semibold text-foreground">Local MVP:</span> balances, positions, and the simulation clock
        are off-chain. Nothing here moves real assets until wired to your production stack.
      </p>

      <h2 className="mt-10 text-xl font-semibold">What Heatwave is</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Heatwave Creator Markets is a <strong className="text-foreground">vault perpetual</strong> style product: traders
        open long or short exposure against pooled liquidity. The interface emphasizes{" "}
        <strong className="text-foreground">oracle price</strong> (fair value from social signals),{" "}
        <strong className="text-foreground">mark price</strong> (tradable level from market OHLC), basis, funding, and
        vault utilization — not a classic bid/ask order book.
      </p>

      <h2 className="mt-10 text-xl font-semibold">Where to go next</h2>
      <ul className="mt-3 list-inside list-disc space-y-2 text-sm text-muted">
        <li>
          <Link className="font-medium text-accent hover:underline" href="/docs/how-it-works">
            How it works
          </Link>{" "}
          — end-to-end flow from discovery to simulation.
        </li>
        <li>
          <Link className="font-medium text-accent hover:underline" href="/markets">
            Markets
          </Link>{" "}
          — browse creators and open the trading workspace.
        </li>
      </ul>
    </article>
  );
}
