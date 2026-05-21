import Link from "next/link";
import { ArrowLeft, Flame } from "lucide-react";
import { DocsNav } from "@/components/docs/DocsNav";

export default function DocsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-card">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link
            href="/markets"
            className="inline-flex items-center gap-2 text-sm font-medium text-muted hover:text-accent"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to app
          </Link>
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-white">
              <Flame className="h-4 w-4" />
            </span>
            <div>
              <div className="text-sm font-semibold">Heatwave</div>
              <div className="text-xs text-muted">Documentation</div>
            </div>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-10 sm:grid-cols-[220px_1fr] sm:px-6 lg:gap-14">
        <aside className="sm:sticky sm:top-10 sm:self-start">
          <p className="mb-4 text-xs font-medium uppercase tracking-wide text-muted">Guide</p>
          <DocsNav />
        </aside>
        <main className="min-w-0 border-t border-border pt-8 sm:border-t-0 sm:pt-0">{children}</main>
      </div>
    </div>
  );
}
