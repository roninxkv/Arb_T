"use client";

interface Point {
  x: number;
  y: number;
}

export function XYChart({
  points,
  color = "#3fbf7f",
  height = 220,
  xLabel,
  yLabel,
  fitLine,
  hLines = [],
  vLines = [],
}: {
  points: Point[];
  color?: string;
  height?: number;
  xLabel?: string;
  yLabel?: string;
  fitLine?: { slope: number; intercept: number };
  hLines?: number[];
  vLines?: number[];
}) {
  const width = 600;
  const pad = { top: 16, right: 16, bottom: 28, left: 48 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  if (points.length === 0) {
    return <div className="text-dim" style={{ fontSize: 12 }}>No data.</div>;
  }

  const sorted = [...points].sort((a, b) => a.x - b.x);
  const xs = sorted.map((p) => p.x);
  const ys = sorted.map((p) => p.y);
  const xMin = Math.min(...xs);
  const xMax = Math.max(...xs);
  const yMinRaw = Math.min(...ys);
  const yMaxRaw = Math.max(...ys);
  const yPad = (yMaxRaw - yMinRaw || 1) * 0.15;
  const yMin = yMinRaw - yPad;
  const yMax = yMaxRaw + yPad;

  const sx = (x: number) => (xMax === xMin ? innerW / 2 : ((x - xMin) / (xMax - xMin)) * innerW);
  const sy = (y: number) => innerH - ((y - yMin) / (yMax - yMin || 1)) * innerH;

  const pathD = sorted.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.x).toFixed(2)} ${sy(p.y).toFixed(2)}`).join(" ");

  let fitPathD: string | null = null;
  if (fitLine) {
    const y0 = fitLine.slope * xMin + fitLine.intercept;
    const y1 = fitLine.slope * xMax + fitLine.intercept;
    fitPathD = `M ${sx(xMin).toFixed(2)} ${sy(y0).toFixed(2)} L ${sx(xMax).toFixed(2)} ${sy(y1).toFixed(2)}`;
  }

  return (
    <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height }}>
      <g transform={`translate(${pad.left},${pad.top})`}>
        <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" />
        <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" />

        {fitPathD && <path d={fitPathD} stroke="#3a4256" strokeWidth={1.5} strokeDasharray="4 3" fill="none" />}
        {hLines
          .filter((y) => y >= yMin && y <= yMax)
          .map((y) => (
            <line key={`h-${y}`} x1={0} y1={sy(y)} x2={innerW} y2={sy(y)} stroke="var(--border)" strokeDasharray="3 3" />
          ))}
        {vLines
          .filter((x) => x >= xMin && x <= xMax)
          .map((x) => (
            <line key={`v-${x}`} x1={sx(x)} y1={0} x2={sx(x)} y2={innerH} stroke="#e5c93f" strokeDasharray="3 3" />
          ))}
        <path d={pathD} stroke={color} strokeWidth={2} fill="none" />
        {sorted.map((p, i) => (
          <circle key={i} cx={sx(p.x)} cy={sy(p.y)} r={3} fill={color} />
        ))}

        <text x={0} y={innerH + 18} fontSize={10} fill="var(--text-dim)">
          {xMin.toFixed(3)}
        </text>
        <text x={innerW} y={innerH + 18} fontSize={10} fill="var(--text-dim)" textAnchor="end">
          {xMax.toFixed(3)}
        </text>
        {xLabel && (
          <text x={innerW / 2} y={innerH + 18} fontSize={10} fill="var(--text-dim)" textAnchor="middle">
            {xLabel}
          </text>
        )}

        <text x={-6} y={innerH} fontSize={10} fill="var(--text-dim)" textAnchor="end">
          {yMin.toFixed(3)}
        </text>
        <text x={-6} y={8} fontSize={10} fill="var(--text-dim)" textAnchor="end">
          {yMax.toFixed(3)}
        </text>
        {yLabel && (
          <text x={-40} y={-4} fontSize={10} fill="var(--text-dim)">
            {yLabel}
          </text>
        )}
      </g>
    </svg>
  );
}
