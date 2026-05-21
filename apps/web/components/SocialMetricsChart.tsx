"use client";

import { useEffect, useMemo, useRef } from "react";
import { useTheme } from "next-themes";
import {
  ColorType,
  CrosshairMode,
  LineSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";

export type SocialMetricPoint = {
  time: number;
  followers: number;
  engagement: number;
  views: number;
  likes: number;
  comments: number;
  mentions: number;
};

type Props = {
  points: SocialMetricPoint[];
  metric: keyof Omit<SocialMetricPoint, "time">;
};

function options(isDark: boolean) {
  return {
    layout: {
      background: { type: ColorType.Solid, color: "transparent" },
      textColor: isDark ? "#e6edf3" : "#1f2937",
    },
    grid: {
      vertLines: { color: isDark ? "#1f2937" : "#e5e7eb" },
      horzLines: { color: isDark ? "#1f2937" : "#e5e7eb" },
    },
    crosshair: { mode: CrosshairMode.Normal },
    rightPriceScale: { borderVisible: false },
    timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false },
  };
}

export function SocialMetricsChart({ points, metric }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";
  const data = useMemo(
    () =>
      points
        .filter((p) => Number.isFinite(p.time + Number(p[metric])))
        .map((p) => ({ time: p.time as UTCTimestamp, value: Number(p[metric]) })),
    [metric, points]
  );

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const chart = createChart(el, { height: 220, width: Math.max(el.clientWidth, 1), ...options(false) });
    chartRef.current = chart;
    const series = chart.addSeries(LineSeries, {
      color: "#f97316",
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
    });
    seriesRef.current = series;
    const ro = new ResizeObserver(([entry]) => {
      if (entry) chart.applyOptions({ width: Math.max(Math.floor(entry.contentRect.width), 1) });
    });
    ro.observe(el);
    return () => {
      ro.disconnect();
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  useEffect(() => {
    chartRef.current?.applyOptions(options(isDark));
  }, [isDark]);

  useEffect(() => {
    seriesRef.current?.setData(data);
    if (data.length) chartRef.current?.timeScale().fitContent();
  }, [data]);

  return <div ref={containerRef} className="h-[220px] w-full" />;
}
