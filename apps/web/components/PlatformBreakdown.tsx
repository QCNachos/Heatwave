"use client";

import { Activity, Eye, Heart, Megaphone, MessageCircle, Repeat2, Users } from "lucide-react";
import type { SocialOracleStatus, SocialPlatformStatus } from "@/lib/types";

const PLATFORMS: { id: string; label: string }[] = [
  { id: "instagram", label: "Instagram" },
  { id: "x", label: "X" },
  { id: "tiktok", label: "TikTok" },
  { id: "youtube", label: "YouTube" },
];

function formatNumber(n: number | undefined | null): string {
  if (n == null || !Number.isFinite(n)) return "—";
  if (n >= 1_000_000_000) return `${(n / 1_000_000_000).toFixed(2)}B`;
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return Math.round(n).toString();
}

function statusBadge(src: SocialPlatformStatus | undefined): { label: string; tone: string } {
  const status = src?.status ?? "not_configured";
  if (status === "ok") return { label: "Live", tone: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300" };
  if (status === "demo_synthetic" || status === "demo_mode")
    return { label: "Demo", tone: "bg-amber-500/15 text-amber-700 dark:text-amber-300" };
  if (status.startsWith("missing")) return { label: "Missing creds", tone: "bg-zinc-500/15 text-zinc-700 dark:text-zinc-300" };
  if (status.includes("error")) return { label: status, tone: "bg-red-500/15 text-red-700 dark:text-red-300" };
  if (status === "not_refreshed") return { label: "Stale", tone: "bg-zinc-500/15 text-zinc-700 dark:text-zinc-300" };
  return { label: status, tone: "bg-zinc-500/15 text-zinc-700 dark:text-zinc-300" };
}

type Props = {
  oracle: SocialOracleStatus;
};

export function PlatformBreakdown({ oracle }: Props) {
  const sources = oracle.sources ?? {};
  const live = oracle.platformsLive ?? PLATFORMS.filter((p) => sources[p.id]?.status === "ok").length;
  const total = oracle.platformsTotal ?? PLATFORMS.length;
  const ageSec = oracle.lastFreshSec;

  return (
    <section className="rounded-xl border border-border bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-foreground">Platform breakdown</h3>
          <p className="text-xs text-muted">
            {live}/{total} platforms live · oracle age {ageSec == null ? "—" : `${Math.round(ageSec)}s`}
            {oracle.dataMode === "demo" ? " · DEMO synthetic" : ""}
          </p>
        </div>
        {oracle.explorerUrl ? (
          <a
            href={oracle.explorerUrl}
            target="_blank"
            rel="noreferrer noopener"
            className="rounded-full bg-emerald-500/15 px-2 py-1 text-xs font-semibold text-emerald-700 dark:text-emerald-300"
          >
            on-chain tx
          </a>
        ) : null}
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {PLATFORMS.map((p) => {
          const src = sources[p.id];
          const badge = statusBadge(src);
          return (
            <div key={p.id} className="rounded-xl border border-border bg-background/60 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold text-foreground">{p.label}</span>
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${badge.tone}`}>{badge.label}</span>
              </div>
              <dl className="mt-3 space-y-1.5 text-muted">
                <Row icon={<Users className="h-3.5 w-3.5" />} label="Followers" value={formatNumber(src?.followers)} />
                <Row icon={<Heart className="h-3.5 w-3.5" />} label="Likes 1h" value={formatNumber(src?.likes_1h)} />
                <Row icon={<MessageCircle className="h-3.5 w-3.5" />} label="Comments 1h" value={formatNumber(src?.comments_1h)} />
                <Row icon={<Eye className="h-3.5 w-3.5" />} label="Views 1h" value={formatNumber(src?.views_1h)} />
                <Row icon={<Repeat2 className="h-3.5 w-3.5" />} label="Shares 1h" value={formatNumber(src?.mentions_1h)} />
                <Row icon={<Activity className="h-3.5 w-3.5" />} label="Eng. rate" value={src?.engagement_rate != null ? `${(src.engagement_rate * 100).toFixed(2)}%` : "—"} />
                <Row icon={<Megaphone className="h-3.5 w-3.5" />} label="Source" value={src?.source ?? "—"} />
              </dl>
              {src?.source_confidence != null ? (
                <div className="mt-2 text-[10px] uppercase tracking-wide text-muted">
                  conf {(src.source_confidence * 100).toFixed(0)}%
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </section>
  );
}

function Row({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="inline-flex items-center gap-1.5">
        {icon}
        {label}
      </span>
      <span className="font-medium text-foreground tabular-nums">{value}</span>
    </div>
  );
}
