"use client";

import { useEffect, useRef } from "react";
import {
  ColorType,
  createChart,
  type CandlestickData,
  type IChartApi,
  type UTCTimestamp,
} from "lightweight-charts";

import type { PriceBar } from "@/types/api";

function toCandlestickData(bars: PriceBar[]): CandlestickData[] {
  return bars.map((b) => ({
    time: (new Date(b.ts).getTime() / 1000) as UTCTimestamp,
    open: b.open,
    high: b.high,
    low: b.low,
    close: b.close,
  }));
}

export function PriceChart({ bars }: { bars: PriceBar[] }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#7b8496",
      },
      grid: {
        vertLines: { color: "#232838" },
        horzLines: { color: "#232838" },
      },
      width: containerRef.current.clientWidth,
      height: 400,
      timeScale: { borderColor: "#232838" },
      rightPriceScale: { borderColor: "#232838" },
    });

    const series = chart.addCandlestickSeries({
      upColor: "#3fbf7f",
      downColor: "#e5534b",
      borderVisible: false,
      wickUpColor: "#3fbf7f",
      wickDownColor: "#e5534b",
    });
    series.setData(toCandlestickData(bars));
    chart.timeScale().fitContent();

    chartRef.current = chart;

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
      chartRef.current = null;
    };
  }, [bars]);

  return <div ref={containerRef} />;
}
