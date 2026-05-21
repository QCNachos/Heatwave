"use client";

import { useEffect, useMemo, useRef } from "react";
import { useTheme } from "next-themes";
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  LineSeries,
  createChart,
  createSeriesMarkers,
  type IChartApi,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type SeriesMarker,
  type DeepPartial,
  type ChartOptions,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import type { Candle, ChartFillTrade } from "@/lib/types";

type Props = {
  candles: Candle[];
  /** When this string changes (e.g. symbol + interval), time scale refits. Live candle updates must not change it. */
  viewResetKey?: string;
  /** Non-synthetic fills get markers when `showFillMarkers` is true */
  fills?: ChartFillTrade[];
  showFillMarkers?: boolean;
  showOracleLine?: boolean;
};

function snapTradeToBarTime(tradeSec: number, barTimes: number[]): number {
  if (!barTimes.length) return tradeSec;
  let lo = 0;
  let hi = barTimes.length - 1;
  let ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (barTimes[mid]! <= tradeSec) {
      ans = mid;
      lo = mid + 1;
    } else hi = mid - 1;
  }
  return ans >= 0 ? barTimes[ans]! : barTimes[0]!;
}

/** Wall-clock trade times vs sim candle times: if tradeSec outside bar range, anchor by fill price on axis. */
function barTimeForFill(
  tradeSec: number,
  bars: { time: UTCTimestamp; open: number; high: number; low: number; close: number }[],
  price: number
): number {
  if (!bars.length) return tradeSec;
  const times = bars.map((b) => b.time as number);
  const minT = times[0]!;
  const maxT = times[times.length - 1]!;
  if (tradeSec >= minT && tradeSec <= maxT) return snapTradeToBarTime(tradeSec, times);

  const inRange = bars.filter((b) => price >= b.low && price <= b.high);
  if (inRange.length) {
    let best = inRange[0]!;
    let bestD = Math.abs(best.close - price);
    for (let i = 1; i < inRange.length; i++) {
      const b = inRange[i]!;
      const d = Math.abs(b.close - price);
      if (d < bestD || (d === bestD && (b.time as number) > (best.time as number))) {
        best = b;
        bestD = d;
      }
    }
    return best.time as number;
  }

  let bestBar = bars[0]!;
  let bestScore = Infinity;
  for (const b of bars) {
    const dist = price < b.low ? b.low - price : price > b.high ? price - b.high : 0;
    const score = dist * 1e6 + Math.abs(b.close - price);
    const bt = b.time as number;
    const bbt = bestBar.time as number;
    if (score < bestScore || (score === bestScore && bt > bbt)) {
      bestScore = score;
      bestBar = b;
    }
  }
  return bestBar.time as number;
}

function chartOptions(isDark: boolean): DeepPartial<ChartOptions> {
  return {
    layout: {
      background: { type: ColorType.Solid, color: isDark ? "#0f1419" : "#ffffff" },
      textColor: isDark ? "#e6edf3" : "#1f2937",
    },
    grid: {
      vertLines: { color: isDark ? "#1f2937" : "#e5e7eb" },
      horzLines: { color: isDark ? "#1f2937" : "#e5e7eb" },
    },
    crosshair: { mode: CrosshairMode.Normal },
    rightPriceScale: {
      borderVisible: false,
      scaleMargins: { top: 0.12, bottom: 0.12 },
    },
    timeScale: {
      borderVisible: false,
      timeVisible: true,
      secondsVisible: false,
      rightOffset: 4,
    },
  };
}

export function CandlestickChart({
  candles,
  viewResetKey = "",
  fills = [],
  showFillMarkers = true,
  showOracleLine = true,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const oracleSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const markersRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const lastFitKeyRef = useRef<string | null>(null);
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const candleData = useMemo(
    () =>
      candles
        .filter((c) => Number.isFinite(c.time + c.open + c.high + c.low + c.close))
        .map((c) => ({
          time: c.time as UTCTimestamp,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        })),
    [candles]
  );

  const oracleData = useMemo(
    () =>
      (showOracleLine ? candles : [])
        .filter((c) => Number.isFinite(c.time + c.oracle))
        .map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.oracle,
        })),
    [candles, showOracleLine]
  );

  const fillMarkers = useMemo((): SeriesMarker<Time>[] => {
    if (!showFillMarkers || !candleData.length) return [];
    const realFills = fills.filter((f) => !f.synthetic);
    type Agg = { side: string; priceUsd: number; count: number };
    const map = new Map<string, Agg>();
    for (const f of realFills) {
      const ms = Date.parse(f.time);
      if (!Number.isFinite(ms)) continue;
      const tradeSec = Math.floor(ms / 1000);
      const barT = barTimeForFill(tradeSec, candleData, f.priceUsd);
      const side = String(f.side || "").toLowerCase();
      if (side !== "long" && side !== "short") continue;
      if (!Number.isFinite(f.priceUsd)) continue;
      const key = `${barT}:${side}`;
      const cur = map.get(key);
      if (cur) {
        const n = cur.count + 1;
        cur.priceUsd = (cur.priceUsd * cur.count + f.priceUsd) / n;
        cur.count = n;
      } else map.set(key, { side, priceUsd: f.priceUsd, count: 1 });
    }
    const out: SeriesMarker<Time>[] = [];
    for (const [key, agg] of map) {
      const barT = Number(key.split(":")[0]!);
      const isLong = agg.side === "long";
      const text = agg.count > 1 ? `${isLong ? "L" : "S"}×${agg.count}` : isLong ? "Buy" : "Sell";
      out.push({
        time: barT as Time,
        position: "atPriceMiddle",
        shape: isLong ? "arrowUp" : "arrowDown",
        color: isLong ? "#16a34a" : "#dc2626",
        price: agg.priceUsd,
        text,
        size: 1,
      });
    }
    out.sort((a, b) => (a.time as number) - (b.time as number));
    return out;
  }, [fills, candleData, showFillMarkers]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const chart = createChart(el, {
      height: 420,
      width: Math.max(el.clientWidth, 1),
      ...chartOptions(false),
    });
    chartRef.current = chart;

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#16a34a",
      downColor: "#dc2626",
      borderVisible: false,
      wickUpColor: "#16a34a",
      wickDownColor: "#dc2626",
    });
    candleSeriesRef.current = candleSeries;

    markersRef.current = createSeriesMarkers(candleSeries, [], { autoScale: false });

    const oracleSeries = chart.addSeries(LineSeries, {
      color: "#7c3aed",
      lineWidth: 2,
      priceLineVisible: true,
      lastValueVisible: true,
    });
    oracleSeriesRef.current = oracleSeries;

    let frame = 0;
    const ro = new ResizeObserver(([entry]) => {
      if (!entry) return;
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        chart.applyOptions({ width: Math.max(Math.floor(entry.contentRect.width), 1) });
      });
    });
    ro.observe(el);

    return () => {
      cancelAnimationFrame(frame);
      ro.disconnect();
      chart.remove();
      chartRef.current = null;
      candleSeriesRef.current = null;
      oracleSeriesRef.current = null;
      markersRef.current = null;
    };
  }, []);

  useEffect(() => {
    chartRef.current?.applyOptions(chartOptions(isDark));
  }, [isDark]);

  useEffect(() => {
    candleSeriesRef.current?.setData(candleData);
    oracleSeriesRef.current?.setData(oracleData);
    markersRef.current?.setMarkers(fillMarkers);
    if (!candleData.length) return;
    if (lastFitKeyRef.current === viewResetKey) return;
    chartRef.current?.timeScale().fitContent();
    lastFitKeyRef.current = viewResetKey;
  }, [candleData, oracleData, viewResetKey, fillMarkers]);

  return <div ref={containerRef} className="w-full min-h-[420px]" />;
}
