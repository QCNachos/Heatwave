"use client";

const STALE_THRESHOLD_SEC = 20 * 60;

type Props = {
  lastFreshSec?: number | null;
  oracleStatus?: string;
};

export function OracleStaleBanner({ lastFreshSec, oracleStatus }: Props) {
  if (lastFreshSec == null || lastFreshSec < STALE_THRESHOLD_SEC) return null;
  if (oracleStatus === "demo_synthetic") return null;

  const minutes = Math.floor(lastFreshSec / 60);
  return (
    <div
      className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-900 dark:text-amber-100"
      role="alert"
    >
      <p className="font-semibold">Oracle data may be stale</p>
      <p className="mt-1 text-xs opacity-90">
        Last oracle print was {minutes} minute{minutes === 1 ? "" : "s"} ago. Prices may not reflect current social
        activity. Use Refresh oracle or wait for the next scheduled update.
      </p>
    </div>
  );
}
