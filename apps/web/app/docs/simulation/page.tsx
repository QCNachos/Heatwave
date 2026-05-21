import Link from "next/link";
import { DocsBreadcrumb } from "@/components/docs/DocsBreadcrumb";

export default function SimulationDocPage() {
  return (
    <article>
      <DocsBreadcrumb
        items={[
          { href: "/docs", label: "Overview" },
          { href: "/docs/how-it-works", label: "How it works" },
          { href: "/docs/simulation", label: "Simulation clock" },
        ]}
      />

      <h1 className="text-3xl font-bold tracking-tight">Simulation clock</h1>
      <p className="mt-2 text-lg text-muted">How &quot;now&quot; is chosen for CSV-backed markets in local mode.</p>

      <p className="mt-6 rounded-lg border border-border bg-card p-4 text-sm leading-relaxed">
        <span className="font-semibold text-foreground">API:</span> <code className="rounded bg-background px-1 py-0.5 text-xs">GET /api/sim/state</code>,{" "}
        <code className="rounded bg-background px-1 py-0.5 text-xs">POST /api/sim/advance-hour</code>,{" "}
        <code className="rounded bg-background px-1 py-0.5 text-xs">POST /api/sim/advance-day</code>,{" "}
        <code className="rounded bg-background px-1 py-0.5 text-xs">POST /api/sim/reset</code>. The UI may expose shortcuts in the top bar.
      </p>

      <h2 className="mt-10 text-xl font-semibold">Why a clock exists</h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Historical hourly rows are stored in order. The server keeps a <strong className="text-foreground">current timestamp / index</strong>{" "}
        into that series. Advancing time moves the active bar so charts, marks, and unrealized PnL line up with the same &quot;as of&quot; moment — useful for demos and backtests before live streaming ingestion exists.
      </p>

      <div className="mt-12 border-t border-border pt-8">
        <Link href="/docs/vault-model" className="text-sm font-semibold text-accent hover:underline">
          Next: Vault model
        </Link>
      </div>
    </article>
  );
}
