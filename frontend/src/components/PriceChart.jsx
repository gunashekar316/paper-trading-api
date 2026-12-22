import { useEffect, useRef } from "react";
import {
  AreaSeries,
  CandlestickSeries,
  HistogramSeries,
  createChart,
} from "lightweight-charts";

function normalizePoints(points) {
  const byTime = new Map();
  for (const p of points || []) {
    const time = Math.floor(new Date(p.timestamp).getTime() / 1000);
    if (!Number.isFinite(time)) continue;
    const open = Number(p.open);
    const high = Number(p.high);
    const low = Number(p.low);
    const close = Number(p.close);
    const volume = Number(p.volume) || 0;
    byTime.set(time, { time, open, high, low, close, volume });
  }
  return Array.from(byTime.values()).sort((a, b) => a.time - b.time);
}

export default function PriceChart({ points, chartType = "candles" }) {
  const containerRef = useRef(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;

    const chart = createChart(container, {
      width: container.clientWidth,
      height: 360,
      layout: {
        background: { color: "#111622" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "#1a2233" },
        horzLines: { color: "#1a2233" },
      },
      rightPriceScale: {
        borderColor: "#232c3f",
      },
      timeScale: {
        borderColor: "#232c3f",
        timeVisible: true,
      },
      crosshair: {
        vertLine: { color: "#3b82f6" },
        horzLine: { color: "#3b82f6" },
      },
    });

    const normalized = normalizePoints(points);

    if (chartType === "area") {
      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: "#3b82f6",
        topColor: "rgba(59, 130, 246, 0.35)",
        bottomColor: "rgba(59, 130, 246, 0.02)",
        lineWidth: 2,
      });
      areaSeries.setData(
        normalized.map((item) => ({ time: item.time, value: item.close }))
      );
    } else {
      const candleSeries = chart.addSeries(CandlestickSeries, {
        upColor: "#22c55e",
        downColor: "#ef4444",
        borderVisible: false,
        wickUpColor: "#22c55e",
        wickDownColor: "#ef4444",
      });
      candleSeries.setData(
        normalized.map(({ time, open, high, low, close }) => ({
          time,
          open,
          high,
          low,
          close,
        }))
      );
    }

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "",
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.82, bottom: 0 },
    });
    volumeSeries.setData(
      normalized.map((item) => ({
        time: item.time,
        value: item.volume,
        color:
          item.close >= item.open
            ? "rgba(34, 197, 94, 0.25)"
            : "rgba(239, 68, 68, 0.25)",
      }))
    );

    chart.timeScale().fitContent();

    const observer = new ResizeObserver((entries) => {
      if (entries[0]) {
        chart.applyOptions({ width: entries[0].contentRect.width });
      }
    });
    observer.observe(container);

    return () => {
      observer.disconnect();
      chart.remove();
    };
  }, [points, chartType]);

  return <div ref={containerRef} style={{ width: "100%", height: 360 }} />;
}