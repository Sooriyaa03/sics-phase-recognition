import { useMemo } from "react";

const FPS = 15;

/* Convert frames → time */
function framesToMinSec(frames) {
  const totalSeconds = Math.round(frames / FPS);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return { minutes, seconds };
}

function formatPhaseName(phase) {
  return phase
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/* Efficiency grade */
function efficiencyLabel(score) {
  if (score >= 90) return "Excellent";
  if (score >= 75) return "Good";
  if (score >= 60) return "Moderate";
  return "Needs Review";
}

export default function PredictionResult({ result }) {
  if (!result) return null;

  const { phaseStats, risks, totalTime } = useMemo(() => {
    const counts = {};
    result.predictions.forEach((p) => {
      counts[p] = (counts[p] || 0) + 1;
    });

    const totalFrames = result.num_frames;

    const stats = Object.entries(counts).map(([phase, frames]) => {
      const percent = (frames / totalFrames) * 100;
      const { minutes, seconds } = framesToMinSec(frames);

      return {
        phase: formatPhaseName(phase),
        rawPhase: phase,
        frames,
        percent,
        duration: `${minutes}m ${seconds}s`,
      };
    });

    const riskPhases = stats.filter((p) => p.percent >= 30);

    return {
      phaseStats: stats,
      risks: riskPhases,
      totalTime: framesToMinSec(totalFrames),
    };
  }, [result]);

  // ✅ USE BACKEND RELATIVE EFFICIENCY
  const efficiency = result.relative_efficiency ?? 100;
  const grade = efficiency > 105 ? "Faster" : efficiency < 95 ? "Slower" : "Average";

  return (
    <div style={containerStyle}>
      <div style={cardStyle}>
        {/* HEADER */}
        <div style={headerStyle}>
          Phase Distribution — {totalTime.minutes}m {totalTime.seconds}s
        </div>

        {/* EFFICIENCY */}
        <div style={efficiencyBox}>
          <div style={efficiencyScoreStyle}>
            Relative Workflow Efficiency: {efficiency} %
          </div>
          <div style={efficiencyGradeStyle}>{grade}</div>
        </div>

        {/* SAFETY */}
        <div style={risks.length ? riskBannerStyle : safeBannerStyle}>
          {risks.length
            ? "⚠ Workflow Risk Detected"
            : "✓ Workflow Within Normal Duration"}
        </div>

        {/* TABLE */}
        <div style={{ overflowX: "auto" }}>
          <table style={tableStyle}>
            <thead>
              <tr>
                <th style={thStyle}>Phase</th>
                <th style={thStyle}>Duration</th>
                <th style={thStyle}>Frames</th>
                <th style={thStyle}>%</th>
              </tr>
            </thead>
            <tbody>
              {phaseStats.map((row) => (
                <tr key={row.phase} style={row.percent >= 30 ? riskRowStyle : null}>
                  <td style={tdStyle}>{row.phase}</td>
                  <td style={tdStyle}>{row.duration}</td>
                  <td style={tdStyle}>{row.frames}</td>
                  <td style={tdStyle}>{row.percent.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* RISK LIST */}
        {risks.length > 0 && (
          <div style={riskListStyle}>
            <strong>Attention:</strong>
            <ul>
              {risks.map((r) => (
                <li key={r.phase}>
                  {r.phase} dominated workflow ({r.percent.toFixed(1)}%)
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

/* styles unchanged */
const containerStyle = { marginTop: "1.2rem" };
const cardStyle = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  boxShadow: "var(--shadow-soft)",
};
const headerStyle = {
  padding: "10px 14px",
  fontSize: "0.9rem",
  fontWeight: 600,
  borderBottom: "1px solid var(--border-subtle)",
};
const efficiencyBox = {
  display: "flex",
  justifyContent: "space-between",
  padding: "10px 14px",
  borderBottom: "1px solid var(--border-subtle)",
};
const efficiencyScoreStyle = { fontWeight: 600 };
const efficiencyGradeStyle = { color: "var(--text-muted)" };
const safeBannerStyle = {
  padding: "8px 14px",
  background: "#1f3d2b",
  color: "#7CFFA5",
};
const riskBannerStyle = {
  padding: "8px 14px",
  background: "#3d1f1f",
  color: "#ff8a8a",
};
const tableStyle = { width: "100%", borderCollapse: "collapse" };
const thStyle = { padding: "10px 14px", textAlign: "left" };
const tdStyle = { padding: "10px 14px" };
const riskRowStyle = { background: "rgba(255, 90, 90, 0.08)" };
const riskListStyle = { padding: "10px 14px", color: "#ffb4b4" };