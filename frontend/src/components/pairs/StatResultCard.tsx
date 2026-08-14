import type { StatResult } from "@/types/api";

function resultLabel(result: StatResult["result"]): string {
  if (result === null || result === undefined) return "n/a";
  if (typeof result === "boolean") return result ? "Yes" : "No";
  if (typeof result === "number") return result.toFixed(3);
  if (typeof result === "string") return result;
  return "n/a";
}

function resultColorClass(stat: StatResult): string {
  if (typeof stat.result === "boolean") return stat.result ? "text-green" : "text-red";
  if (stat.significance?.is_significant === true) return "text-green";
  if (stat.significance?.is_significant === false) return "text-red";
  return "text-dim";
}

export function StatResultCard({ title, stat }: { title: string; stat: StatResult }) {
  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span style={{ fontSize: 13, fontWeight: 600 }}>{title}</span>
        <span className={`mono ${resultColorClass(stat)}`} style={{ fontSize: 12, fontWeight: 600 }}>
          {resultLabel(stat.result)}
        </span>
      </div>

      <div style={{ fontSize: 12 }}>{stat.interpretation}</div>

      <div className="mono text-dim" style={{ fontSize: 11, display: "flex", flexWrap: "wrap", gap: 12 }}>
        {Object.entries(stat.statistics).map(([k, v]) => (
          <span key={k}>
            {k}={typeof v === "number" ? v.toFixed(4) : String(v)}
          </span>
        ))}
        {stat.significance?.p_value !== undefined && (
          <span>p_value={Number(stat.significance.p_value).toFixed(4)}</span>
        )}
      </div>

      {stat.warnings.length > 0 && (
        <div style={{ fontSize: 11 }} className="text-red">
          {stat.warnings.map((w) => (
            <div key={w}>Warning: {w}</div>
          ))}
        </div>
      )}
    </div>
  );
}
