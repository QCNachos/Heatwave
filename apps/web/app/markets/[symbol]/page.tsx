"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Check, Pause, Play, RefreshCw } from "lucide-react";
import { apiGet, apiPost, apiPostAuth } from "@/lib/api";
import { DevnetFundsPanel } from "@/components/DevnetFundsPanel";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { OracleStaleBanner } from "@/components/OracleStaleBanner";
import type { Candle, ChartFillTrade, MarketDetail, PortfolioResponse } from "@/lib/types";
import { BotTradesPanel } from "@/components/BotTradesPanel";
import { CandlestickChart } from "@/components/CandlestickChart";
import { MetricCard } from "@/components/MetricCard";
import { OnchainTradePanel } from "@/components/OnchainTradePanel";
import { OpenPositions } from "@/components/OpenPositions";
import { PlatformBreakdown } from "@/components/PlatformBreakdown";
import { RecentTrades } from "@/components/RecentTrades";
import { SocialMetricsChart } from "@/components/SocialMetricsChart";
import { TradePanel } from "@/components/TradePanel";
import { VaultStats } from "@/components/VaultStats";
import type { SocialMetricPoint } from "@/lib/types";

const TF_OPTIONS = [
  { param: "1m", label: "1m" },
  { param: "5m", label: "5m" },
  { param: "15m", label: "15m" },
  { param: "1h", label: "1H" },
  { param: "4h", label: "4H" },
  { param: "1d", label: "1D" },
  { param: "1w", label: "1W" },
];

const SPEED_OPTIONS = [
  { label: "1s", value: 1000 },
  { label: "2s", value: 2000 },
  { label: "5s", value: 5000 },
];

export default function MarketSymbolPage() {
  const params = useParams<{ symbol: string }>();
  const symbol = (params?.symbol || "").toUpperCase();
  const [detail, setDetail] = useState<MarketDetail | null>(null);
  const [candles, setCandles] = useState<Candle[]>([]);
  const [interval, setInterval] = useState("1h");
  const [trades, setTrades] = useState<
    { priceUsd: number; sizeContracts: number; side: string; time: string; synthetic?: boolean }[]
  >([]);
  const [portfolio, setPortfolio] = useState<PortfolioResponse | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(2000);
  const [refreshingOracle, setRefreshingOracle] = useState(false);
  const [showChartFills, setShowChartFills] = useState(true);
  const [showOraclePrice, setShowOraclePrice] = useState(true);
  const [selectedPlatform, setSelectedPlatform] = useState("instagram");
  const [socialHistory, setSocialHistory] = useState<SocialMetricPoint[]>([]);
  const [socialMetric, setSocialMetric] = useState<keyof Omit<SocialMetricPoint, "time" | "timestampUtc" | "source" | "status">>("followers");
  const refreshSeq = useRef(0);

  const refresh = useCallback(async () => {
    if (!symbol) return;
    const seq = ++refreshSeq.current;
    setLoadError(false);
    try {
      const d = await apiGet<MarketDetail>(`/api/markets/${symbol}`);
      if (seq !== refreshSeq.current) return;
      setDetail(d);
    } catch {
      if (seq !== refreshSeq.current) return;
      setDetail(null);
      setLoadError(true);
      return;
    }

    try {
      const chartSymbols = ["CLAV", "RAIN", "KAI"];
      if (chartSymbols.includes(symbol)) {
        const c = await apiGet<{ candles: Candle[] }>(
          `/api/markets/${symbol}/candles?interval=${encodeURIComponent(interval)}`
        );
        if (seq !== refreshSeq.current) return;
        setCandles(c.candles || []);
        const t = await apiGet<{ trades: typeof trades }>(`/api/markets/${symbol}/recent-trades`);
        if (seq !== refreshSeq.current) return;
        setTrades(t.trades || []);
      } else {
        if (seq !== refreshSeq.current) return;
        setCandles([]);
        setTrades([]);
      }
    } catch {
      if (seq !== refreshSeq.current) return;
      setCandles([]);
      setTrades([]);
    }

    try {
      const portfolioData = await apiGet<PortfolioResponse>("/api/portfolio");
      if (seq !== refreshSeq.current) return;
      setPortfolio(portfolioData);
    } catch {
      if (seq !== refreshSeq.current) return;
      setPortfolio(null);
    }
  }, [symbol, interval]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const onTick = () => void refresh();
    window.addEventListener("hw-sim-tick", onTick);
    return () => window.removeEventListener("hw-sim-tick", onTick);
  }, [refresh]);

  useEffect(() => {
    if (symbol !== "CLAV" || !playing) return;
    const id = window.setInterval(async () => {
      await apiPost("/api/sim/advance", { steps: 1 });
      window.dispatchEvent(new Event("hw-sim-tick"));
      await refresh();
    }, speedMs);
    return () => window.clearInterval(id);
  }, [playing, refresh, speedMs, symbol]);

  useEffect(() => {
    if (symbol !== "RAIN") return;
    let inFlight = false;
    const poll = async () => {
      if (inFlight) return;
      inFlight = true;
      try {
        await apiGet("/api/oracle/RAIN/status");
        await refresh();
      } catch {
        /* status poll is best-effort; manual refresh still available */
      } finally {
        inFlight = false;
      }
    };
    void poll();
    const id = window.setInterval(poll, 30_000);
    return () => window.clearInterval(id);
  }, [refresh, symbol]);

  useEffect(() => {
    if (symbol !== "RAIN" || !selectedPlatform) return;
    let alive = true;
    apiGet<{ points: SocialMetricPoint[] }>(`/api/oracle/${symbol}/${selectedPlatform}/history`)
      .then((res) => {
        if (alive) setSocialHistory(res.points || []);
      })
      .catch(() => {
        if (alive) setSocialHistory([]);
      });
    return () => {
      alive = false;
    };
  }, [symbol, selectedPlatform, detail?.socialOracle?.timestampUtc]);

  const refreshRainOracle = async () => {
    setRefreshingOracle(true);
    try {
      await apiPostAuth("/api/oracle/RAIN/refresh");
      await refresh();
    } finally {
      setRefreshingOracle(false);
    }
  };

  if (loadError) {
    return (
      <div className="space-y-2">
        <p className="text-sm text-red-600">Market not found.</p>
        <Link href="/markets" className="text-sm font-medium text-accent">
          Back to markets
        </Link>
      </div>
    );
  }

  if (!detail) {
    return <LoadingSpinner label="Loading market…" className="py-12" />;
  }

  if (detail.marketMode === "placeholder" && detail.message) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-muted">{detail.message}</p>
        <Link href="/markets" className="text-sm font-medium text-accent">
          Back to markets
        </Link>
      </div>
    );
  }

  const pos = portfolio?.positions.filter((x) => x.marketSymbol === symbol && x.status === "open") || [];
  const chartFills: ChartFillTrade[] = [
    ...trades.filter((t) => !t.synthetic),
    ...pos.map((p) => ({
      time: p.openedAt,
      side: p.side,
      priceUsd: p.entryPriceUsd,
    })),
  ];
  const showPrices = detail.oracleStatus !== "missing_data" && detail.markPriceUsd != null;
  const positive = (detail.change24hPct ?? 0) >= 0;
  const basisPct = detail.oracleBasis != null ? detail.oracleBasis * 100 : detail.oracleBasisPct ?? 0;
  const pythConfidencePct = typeof detail.pyth?.confidencePct === "number" ? detail.pyth.confidencePct : null;
  const pythAgeSec = typeof detail.pyth?.ageSec === "number" ? detail.pyth.ageSec : null;

  const chartSubtitle =
    symbol === "CLAV"
      ? "Demo replay: CSV oracle + market candles. Production requires real fills."
      : symbol === "RAIN"
        ? "Oracle updates every 15m; 1m market candles move between prints in demo mode."
        : symbol === "KAI"
          ? "Pyth SOL/USD (Hermes) + CoinGecko SOL history — scaled index test harness."
          : "";

  const modeBadge =
    detail.marketMode === "simulation" ? (
      <span className="rounded-full bg-amber-500/20 px-2 py-0.5 text-xs font-semibold text-amber-800 dark:text-amber-200">
        Simulation
      </span>
    ) : detail.marketMode === "social_oracle" ? (
      <span className="rounded-full bg-blue-500/15 px-2 py-0.5 text-xs font-semibold text-blue-800 dark:text-blue-200">
        Social oracle
      </span>
    ) : detail.marketMode === "pyth_test" ? (
      <span className="rounded-full bg-violet-500/15 px-2 py-0.5 text-xs font-semibold text-violet-800 dark:text-violet-200">
        Pyth test
      </span>
    ) : null;

  const chartEligible = ["CLAV", "RAIN", "KAI"].includes(symbol);

  return (
    <div className="space-y-6">
      {detail.socialOracle || detail.marketMode === "social_oracle" ? (
        <OracleStaleBanner
          lastFreshSec={detail.socialOracle?.lastFreshSec ?? undefined}
          oracleStatus={detail.socialOracle?.oracleStatus ?? detail.oracleStatus}
        />
      ) : null}
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-foreground">{detail.name}</h1>
            {detail.verified ? <Check className="h-5 w-5 text-accent" aria-label="Verified" /> : null}
            <span className="text-sm text-muted">{symbol}</span>
            {modeBadge}
            {detail.tag ? (
              <span className="rounded-full bg-card px-2 py-0.5 text-xs font-medium text-muted ring-1 ring-border">
                {detail.tag}
              </span>
            ) : null}
          </div>
          {detail.snapshotNote ? <p className="mt-2 text-xs text-muted">{detail.snapshotNote}</p> : null}

          {showPrices ? (
            <>
              <div className="mt-2 flex flex-wrap items-baseline gap-3">
                <span className="text-3xl font-semibold tabular-nums">${detail.markPriceUsd!.toFixed(2)}</span>
                <span className={positive ? "text-green-600" : "text-red-600"}>
                  {positive ? "+" : ""}
                  {(detail.change24hPct ?? 0).toFixed(2)}% <span className="text-muted">24h</span>
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <MetricCard label="Oracle price" value={`$${(detail.oraclePriceUsd ?? 0).toFixed(2)}`} />
                <MetricCard label="Mark price" value={`$${(detail.markPriceUsd ?? 0).toFixed(2)}`} />
                <MetricCard label="Oracle basis" value={`${basisPct >= 0 ? "+" : ""}${basisPct.toFixed(3)}%`} />
                <MetricCard
                  label="Funding (8h)"
                  value={detail.fundingRate8h != null ? `${(detail.fundingRate8h * 100).toFixed(4)}%` : "—"}
                />
                <MetricCard
                  label="Popularity"
                  value={
                    (detail.socialOracle?.normalizedPopularityScore ?? detail.normalizedPopularityScore) != null
                      ? (detail.socialOracle?.normalizedPopularityScore ?? detail.normalizedPopularityScore)!.toFixed(1)
                      : "—"
                  }
                />
                <MetricCard
                  label="Level score"
                  value={
                    (detail.socialOracle?.levelScore ?? detail.levelScore) != null
                      ? (detail.socialOracle?.levelScore ?? detail.levelScore)!.toFixed(1)
                      : "—"
                  }
                />
                <MetricCard
                  label="Momentum"
                  value={
                    (detail.socialOracle?.momentumScore ?? detail.momentumScore) != null
                      ? (detail.socialOracle?.momentumScore ?? detail.momentumScore)!.toFixed(1)
                      : "—"
                  }
                />
                <MetricCard
                  label="Oracle confidence"
                  value={
                    detail.socialOracle?.confidence != null
                      ? `${Math.round(detail.socialOracle.confidence * 100)}%`
                      : detail.oracleConfidence != null
                        ? `${Math.round(detail.oracleConfidence)}%`
                      : "—"
                  }
                />
                {symbol === "KAI" ? (
                  <>
                    <MetricCard label="Pyth age" value={pythAgeSec == null ? "—" : `${Math.round(pythAgeSec)}s`} />
                    <MetricCard
                      label="Pyth conf"
                      value={pythConfidencePct == null ? "—" : `${pythConfidencePct.toFixed(4)}%`}
                    />
                    <MetricCard label="Pyth stale" value={detail.oracleStale ? "Yes" : "No"} />
                  </>
                ) : null}
                <MetricCard
                  label="24h volume"
                  value={`$${((detail.volume24hUsd ?? 0) / 1e6).toFixed(2)}M`}
                />
                <MetricCard
                  label="Open interest"
                  value={`$${((detail.openInterestUsd ?? 0) / 1e6).toFixed(2)}M`}
                />
              </div>
            </>
          ) : (
            <p className="mt-3 text-sm text-muted">Configure oracle data to see live marks.</p>
          )}

          <div className="mt-3 flex gap-2">
            {symbol === "RAIN" ? (
              <button
                type="button"
                onClick={() => void refreshRainOracle()}
                disabled={refreshingOracle}
                className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-foreground hover:bg-card disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${refreshingOracle ? "animate-spin" : ""}`} />
                Refresh oracle
              </button>
            ) : null}
            <button
              type="button"
              className="rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted"
              disabled
            >
              Add to watchlist
            </button>
            <button
              type="button"
              className="rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted"
              disabled
            >
              Share
            </button>
          </div>
        </div>
        <div className="w-full max-w-sm shrink-0 space-y-4">
          {symbol === "RAIN" ? (
            <>
              <OnchainTradePanel symbol={symbol} detail={detail} onTraded={() => void refresh()} />
              <DevnetFundsPanel />
            </>
          ) : (
            <TradePanel symbol={symbol} detail={detail} onTraded={() => void refresh()} />
          )}
        </div>
      </div>

      {detail.socialOracle ? <PlatformBreakdown oracle={detail.socialOracle} /> : null}

      {symbol === "RAIN" ? <BotTradesPanel symbol={symbol} /> : null}

      {symbol === "RAIN" && detail.socialOracle ? (
        <RainSourceStatus
          detail={detail}
          selectedPlatform={selectedPlatform}
          onSelectPlatform={setSelectedPlatform}
          socialHistory={socialHistory}
          metric={socialMetric}
          onMetricChange={setSocialMetric}
        />
      ) : null}

      {chartEligible && candles.length ? (
        <section className="rounded-xl border border-border bg-card p-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-2 text-xs font-medium text-muted">
              {TF_OPTIONS.map(({ param, label }) => (
                <button
                  key={param}
                  type="button"
                  onClick={() => setInterval(param)}
                  className={
                    interval === param ? "rounded-md bg-accent/15 px-2 py-1 text-accent" : "rounded-md px-2 py-1 opacity-70 hover:bg-background"
                  }
                >
                  {label}
                </button>
              ))}
            </div>
            {symbol === "CLAV" ? (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setPlaying((v) => !v)}
                  className="inline-flex items-center gap-1 rounded-md border border-border px-2 py-1 text-foreground hover:bg-background"
                >
                  {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                  {playing ? "Pause" : "Play"}
                </button>
                {SPEED_OPTIONS.map((s) => (
                  <button
                    key={s.value}
                    type="button"
                    onClick={() => setSpeedMs(s.value)}
                    className={
                      speedMs === s.value
                        ? "rounded-md bg-accent/15 px-2 py-1 text-accent"
                        : "rounded-md px-2 py-1 text-muted hover:bg-background"
                    }
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            ) : null}
            <label className="inline-flex cursor-pointer select-none items-center gap-2 text-[11px] font-medium text-muted">
              <input
                type="checkbox"
                checked={showChartFills}
                onChange={(e) => setShowChartFills(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-border text-accent focus:ring-accent"
              />
              Fills on chart
            </label>
            <label className="inline-flex cursor-pointer select-none items-center gap-2 text-[11px] font-medium text-muted">
              <input
                type="checkbox"
                checked={showOraclePrice}
                onChange={(e) => setShowOraclePrice(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-border text-accent focus:ring-accent"
              />
              Show oracle price
            </label>
            <span className="max-w-[220px] text-right text-[10px] leading-snug text-muted md:max-w-none">{chartSubtitle}</span>
          </div>
          <CandlestickChart
            candles={candles}
            viewResetKey={`${symbol}-${interval}`}
            fills={chartFills}
            showFillMarkers={showChartFills}
            showOracleLine={showOraclePrice}
          />
        </section>
      ) : chartEligible && !candles.length ? (
        <section className="rounded-xl border border-dashed border-border bg-card/50 p-6 text-center text-sm text-muted">
          No candle data for this interval yet.
        </section>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <OpenPositions positions={pos} onChanged={() => void refresh()} />
        </div>
        <RecentTrades trades={trades} />
      </div>

      {detail.vault ? <VaultStats detail={detail} /> : null}
    </div>
  );
}

function RainSourceStatus({
  detail,
  selectedPlatform,
  onSelectPlatform,
  socialHistory,
  metric,
  onMetricChange,
}: {
  detail: MarketDetail;
  selectedPlatform: string;
  onSelectPlatform: (platform: string) => void;
  socialHistory: SocialMetricPoint[];
  metric: keyof Omit<SocialMetricPoint, "time" | "timestampUtc" | "source" | "status">;
  onMetricChange: (metric: keyof Omit<SocialMetricPoint, "time" | "timestampUtc" | "source" | "status">) => void;
}) {
  const social = detail.socialOracle;
  const sources = social?.sources || {};
  const sourceEntries = Object.entries(sources);
  return (
    <section className="rounded-xl border border-border bg-card/80 p-4 text-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-xs uppercase tracking-wide text-muted">Social Inputs</div>
          <div className="mt-1 flex items-center gap-2">
            <span className="text-lg font-semibold text-foreground">
              {social?.confidence != null ? `${Math.round(social.confidence * 100)}% confidence` : "Oracle pending"}
            </span>
            <span className="rounded-full bg-accent/15 px-2 py-0.5 text-[10px] font-semibold text-accent">
              {(social?.oracleStatus || detail.oracleStatus || "unknown").replaceAll("_", " ")}
            </span>
          </div>
        </div>
        <div className="text-right text-xs text-muted">
          <p>{social?.timestampUtc ? `Last refresh ${new Date(social.timestampUtc).toLocaleString()}` : "Not refreshed yet"}</p>
          {social?.nextRefreshEligibleUtc ? <p>Next eligible {new Date(social.nextRefreshEligibleUtc).toLocaleTimeString()}</p> : null}
        </div>
      </div>
      <div className="grid gap-3 lg:grid-cols-2 2xl:grid-cols-3">
        {sourceEntries.length ? (
          sourceEntries.map(([platform, source]) => (
            <SourceCard
              key={platform}
              platform={platform}
              source={source}
              selected={platform === selectedPlatform}
              onClick={() => onSelectPlatform(platform)}
            />
          ))
        ) : (
          <>
            <SourceCard platform="instagram" selected={selectedPlatform === "instagram"} onClick={() => onSelectPlatform("instagram")} />
            <SourceCard platform="x" selected={selectedPlatform === "x"} onClick={() => onSelectPlatform("x")} />
          </>
        )}
      </div>
      <div className="mt-4 rounded-xl border border-border bg-background/70 p-3">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-xs uppercase tracking-wide text-muted">{platformStyle(selectedPlatform).label} history</div>
            <div className="text-sm font-semibold text-foreground">{metric.replaceAll("_", " ")}</div>
          </div>
          <div className="flex flex-wrap gap-1 text-[11px]">
            {(["followers", "engagement", "views", "likes", "comments", "mentions"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => onMetricChange(m)}
                className={metric === m ? "rounded-md bg-accent/15 px-2 py-1 text-accent" : "rounded-md px-2 py-1 text-muted hover:bg-card"}
              >
                {m}
              </button>
            ))}
          </div>
        </div>
        {socialHistory.length ? (
          <SocialMetricsChart points={socialHistory} metric={metric} />
        ) : (
          <div className="flex h-[220px] items-center justify-center rounded-lg border border-dashed border-border text-xs text-muted">
            No {platformStyle(selectedPlatform).label} history yet. Refresh oracle to collect observations.
          </div>
        )}
      </div>
    </section>
  );
}

function platformStyle(platform: string) {
  if (platform === "instagram") {
    return {
      label: "Instagram",
      accent: "from-fuchsia-500 via-pink-500 to-orange-400",
      chip: "bg-pink-500/15 text-pink-200",
    };
  }
  if (platform === "x") {
    return {
      label: "X",
      accent: "from-slate-100 to-slate-400",
      chip: "bg-slate-500/15 text-slate-200",
    };
  }
  if (platform === "tiktok") {
    return {
      label: "TikTok",
      accent: "from-cyan-400 via-white to-red-400",
      chip: "bg-cyan-500/15 text-cyan-200",
    };
  }
  if (platform === "youtube") {
    return {
      label: "YouTube",
      accent: "from-red-600 to-red-400",
      chip: "bg-red-500/15 text-red-200",
    };
  }
  return {
    label: platform.toUpperCase(),
    accent: "from-accent to-orange-300",
    chip: "bg-accent/15 text-accent",
  };
}

function metricNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : undefined;
}

function formatCompact(value?: number) {
  if (value == null) return "—";
  return Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(value);
}

function SourceCard({
  platform,
  source,
  selected = false,
  onClick,
}: {
  platform: string;
  source?: Record<string, unknown>;
  selected?: boolean;
  onClick?: () => void;
}) {
  const style = platformStyle(platform);
  const status = String(source?.status || "not_refreshed");
  const ok = status === "ok";
  const followers = metricNumber(source?.followers);
  const likes = metricNumber(source?.likes_1h);
  const comments = metricNumber(source?.comments_1h);
  const views = metricNumber(source?.views_1h);
  const mentions = metricNumber(source?.mentions_1h);
  const error = typeof source?.error === "string" ? source.error : undefined;
  const rawSource =
    typeof source?.raw === "object" && source.raw ? (source.raw as Record<string, unknown>).source : undefined;
  const sourceName = typeof source?.source === "string" ? source.source : typeof rawSource === "string" ? rawSource : undefined;
  const sourceConfidence = metricNumber(source?.source_confidence);
  const rolling = typeof source?.raw === "object" && source.raw ? (source.raw as Record<string, unknown>).rolling_1h : undefined;
  const rollingEngagement =
    typeof rolling === "object" && rolling ? metricNumber((rolling as Record<string, unknown>).engagement) : undefined;
  const engagement = rollingEngagement ?? (likes ?? 0) + (comments ?? 0) + (mentions ?? 0) + (views ?? 0) * 0.05;
  const lastAttemptedAt = typeof source?.lastAttemptedAt === "string" ? source.lastAttemptedAt : undefined;
  const lastSuccessAt = typeof source?.lastSuccessAt === "string" ? source.lastSuccessAt : undefined;
  const retryInSec = metricNumber(source?.retryInSec);
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={`rounded-xl border bg-background/80 p-3 text-left shadow-sm transition hover:border-accent/50 ${
        selected ? "border-accent/70 ring-1 ring-accent/20" : "border-border"
      }`}
    >
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className={`h-8 w-8 rounded-lg bg-gradient-to-br ${style.accent}`} />
          <div>
            <div className="font-semibold text-foreground">{style.label}</div>
            <div className="text-[11px] text-muted">{sourceName ? sourceName.replaceAll("_", " ") : "not connected"}</div>
          </div>
        </div>
        <span
          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
            ok ? "bg-green-500/15 text-green-300" : "bg-amber-500/15 text-amber-200"
          }`}
        >
            {status.replaceAll("_", " ")}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-x-5 gap-y-2 text-xs sm:grid-cols-3">
        <Stat label="Followers" value={formatCompact(followers)} strong />
        <Stat label="1h Eng." value={formatCompact(engagement)} strong />
        <Stat label="Views" value={formatCompact(views)} />
        <Stat label="Likes" value={formatCompact(likes)} />
        <Stat label="Comments" value={formatCompact(comments)} />
        <Stat label={platform === "x" ? "Retweets" : "Mentions"} value={formatCompact(mentions)} />
      </div>
      <div className="mt-3 space-y-1 border-t border-border pt-2 text-[10px] text-muted">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>
            {sourceConfidence != null ? `${Math.round(sourceConfidence * 100)}% source confidence` : "Source confidence pending"}
          </span>
          {retryInSec != null && retryInSec > 0 ? (
            <span className="text-amber-600 dark:text-amber-300">Retry in {retryInSec}s</span>
          ) : null}
        </div>
        {lastAttemptedAt ? (
          <p>Last fetch {new Date(lastAttemptedAt).toLocaleString()}</p>
        ) : null}
        {lastSuccessAt && !ok ? <p>Last OK {new Date(lastSuccessAt).toLocaleString()}</p> : null}
        {!ok && error ? <p className="text-amber-600 dark:text-amber-300">{error}</p> : null}
      </div>
    </button>
  );
}

function Stat({ label, value, strong = false }: { label: string; value: string; strong?: boolean }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wide text-muted">{label}</div>
      <div className={`mt-0.5 tabular-nums text-foreground ${strong ? "text-sm font-semibold" : "font-medium"}`}>{value}</div>
    </div>
  );
}
