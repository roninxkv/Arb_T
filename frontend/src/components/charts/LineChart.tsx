"use client";

import { useEffect, useRef } from "react";
import { ColorType, createChart, type IChartApi, type UTCTimestamp } from "lightweight-charts";

export interface NamedSeries {
  name: string;
  color: string;
  data: { ts: string; value: number }[];
}

export function LineChart({
  series,
  height = 220,
  referenceLines = [],
}: {
  series: NamedSeries[];
  height?: number;
  referenceLines?: number[];
}) {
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
      height,
      timeScale: { borderColor: "#232838" },
      rightPriceScale: { borderColor: "#232838" },
    });

    series.forEach((s, i) => {
      const line = chart.addLineSeries({ color: s.color, lineWidth: 2, title: s.name });
      line.setData(
        s.data.map((p) => ({
          time: (new Date(p.ts).getTime() / 1000) as UTCTimestamp,
          value: p.value,
        }))
      );
      if (i === 0) {
        for (const level of referenceLines) {
          line.createPriceLine({
            price: level,
            color: "#3a4256",
            lineWidth: 1,
            lineStyle: 2,
            axisLabelVisible: true,
            title: String(level),
          });
        }
      }
    });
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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [series, height, referenceLines]);

  return <div ref={containerRef} />;
}
