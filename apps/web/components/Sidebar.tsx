"use client";

import { Bot, BookOpen, Flame, Home, LineChart, Settings, TrendingUp, Wallet } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/markets", label: "Markets", icon: LineChart },
  { href: "/bots", label: "Bot Traders", icon: Bot },
  { href: "/docs", label: "Docs", icon: BookOpen },
  { href: "/markets", label: "Trending", icon: TrendingUp, disabled: true },
  { href: "/markets", label: "Watchlist", icon: Home, disabled: true },
  { href: "/portfolio", label: "Portfolio", icon: Wallet },
  { href: "/markets", label: "Settings", icon: Settings, disabled: true },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-card px-3 py-6">
      <Link href="/markets" className="mb-8 flex items-center gap-2 px-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent text-white">
          <Flame className="h-5 w-5" />
        </span>
        <div className="leading-tight">
          <div className="text-sm font-semibold text-foreground">Heatwave</div>
          <div className="text-xs text-muted">Creator Markets</div>
        </div>
      </Link>
      <nav className="flex flex-1 flex-col gap-1">
        {links.map((l) => {
          const active =
            !l.disabled &&
            (pathname === l.href || (l.href !== "/docs" && pathname.startsWith(l.href + "/")) || (l.href === "/docs" && pathname.startsWith("/docs")));
          const Icon = l.icon;
          return (
            <Link
              key={l.label}
              href={l.disabled ? "#" : l.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${
                l.disabled
                  ? "cursor-not-allowed text-muted opacity-50"
                  : active
                    ? "bg-accent text-white"
                    : "text-foreground hover:bg-background"
              }`}
              onClick={(e) => l.disabled && e.preventDefault()}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {l.label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-6 rounded-xl border border-border bg-background p-3">
        <p className="text-xs font-medium text-foreground">Invite friends</p>
        <p className="mt-1 text-xs text-muted">Earn when they trade.</p>
        <button
          type="button"
          className="mt-3 w-full rounded-lg bg-accent py-2 text-xs font-semibold text-white"
        >
          Invite
        </button>
      </div>
    </aside>
  );
}
