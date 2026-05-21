"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type NavItem = { href: string; label: string };

const groups: { title: string; items: NavItem[] }[] = [
  {
    title: "Getting started",
    items: [
      { href: "/docs", label: "Platform overview" },
      { href: "/docs/how-it-works", label: "How it works" },
      { href: "/markets", label: "Markets (app)" },
    ],
  },
  {
    title: "Product",
    items: [
      { href: "/markets", label: "Discovery" },
      { href: "/portfolio", label: "Portfolio" },
    ],
  },
  {
    title: "Protocol",
    items: [
      { href: "/docs/simulation", label: "Simulation clock" },
      { href: "/docs/vault-model", label: "Vault model" },
      { href: "/docs/on-chain", label: "Solana program" },
    ],
  },
];

export function DocsNav() {
  const pathname = usePathname();
  return (
    <nav className="space-y-8 text-sm">
      {groups.map((g) => (
        <div key={g.title}>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">{g.title}</p>
          <ul className="space-y-1">
            {g.items.map((item) => {
              const active = pathname === item.href;
              return (
                <li key={item.href + item.label}>
                  <Link
                    href={item.href}
                    className={`block rounded-md px-2 py-1.5 ${
                      active ? "bg-accent/15 font-medium text-accent" : "text-foreground hover:bg-card"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
