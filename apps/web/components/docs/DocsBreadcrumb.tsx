import Link from "next/link";

type Crumb = { href: string; label: string };

export function DocsBreadcrumb({ items }: { items: Crumb[] }) {
  return (
    <div className="mb-8 flex flex-wrap gap-x-1 text-xs text-muted">
      {items.map((c, i) => (
        <span key={c.href} className="inline-flex items-center gap-1">
          {i > 0 ? <span className="text-border">·</span> : null}
          {i === items.length - 1 ? (
            <span className="font-medium text-foreground">{c.label}</span>
          ) : (
            <Link href={c.href} className="hover:text-accent">
              {c.label}
            </Link>
          )}
        </span>
      ))}
    </div>
  );
}
