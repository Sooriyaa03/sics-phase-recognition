import { useMemo } from "react";

const FPS = 15;

/**
 * Convert frames → { minutes, seconds }
 */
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

/**
 * Compute workflow efficiency score (0–100)
 */
function computeEfficiency(stats, totalFrames, predictions) {
  let score = 100;

  // Background / idle time penalty
  const bg = stats.find(
    (p) => p.rawPhase.toLowerCase() === "background"
  );

  if (bg) {
    if (bg.percent > 30) score -= 20;
    else if (bg.percent > 20) score -= 10;
    else if (bg.percent > 10) score -= 5;
  }

  // Dominant phase imbalance
  if (stats.some((p) => p.percent > 30)) score -= 10;

  // Prolonged phases
  stats.forEach((p) => {
    if (p.percent > 25) score -= 5;
  });

  // Too many workflow switches
  let segments = 1;
  for (let i = 1; i < predictions.length; i++) {
    if (predictions[i] !== predictions[i - 1]) segments++;
  }

  if (segments > 40) score -= 10;
  else if (segments > 20) score -= 5;

  return Math.max(score, 0);
}

/**
 * Efficiency grade label
 */
function efficiencyLabel(score) {
  if (score >= 90) return "Excellent";
  if (score >= 75) return "Good";
  if (score >= 60) return "Moderate";
  return "Needs Review";
}

export default function PredictionResult({ result }) {
  if (!result) return null;

  const { phaseStats, risks, totalTime, efficiency } = useMemo(() => {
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

    // ⚠ risk detection (>30%)
    const riskPhases = stats.filter((p) => p.percent >= 30);

    const efficiencyScore = computeEfficiency(
      stats,
      totalFrames,
      result.predictions
    );

    return {
      phaseStats: stats,
      risks: riskPhases,
      totalTime: framesToMinSec(totalFrames),
      efficiency: efficiencyScore,
    };
  }, [result]);

  const grade = efficiencyLabel(efficiency);

  return (
    <div style={containerStyle}>
      <div style={cardStyle}>
        {/* HEADER */}
        <div style={headerStyle}>
          Phase Distribution — {totalTime.minutes}m{" "}
          {totalTime.seconds}s
        </div>

        {/* ✅ EFFICIENCY SCORE */}
        <div style={efficiencyBox}>
          <div style={efficiencyScoreStyle}>
            Workflow Efficiency: {efficiency} / 100
          </div>
          <div style={efficiencyGradeStyle}>
            {grade}
          </div>
        </div>

        {/* ✅ SAFETY STATUS */}
        <div
          style={
            risks.length > 0
              ? riskBannerStyle
              : safeBannerStyle
          }
        >
          {risks.length > 0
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
              {phaseStats.map((row) => {
                const isRisk = row.percent >= 30;

                return (
                  <tr
                    key={row.phase}
                    style={isRisk ? riskRowStyle : null}
                  >
                    <td style={tdStyle}>{row.phase}</td>
                    <td style={tdStyle}>{row.duration}</td>
                    <td style={tdStyle}>{row.frames}</td>
                    <td style={tdStyle}>
                      {row.percent.toFixed(1)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* ⚠ LIST RISK PHASES */}
        {risks.length > 0 && (
          <div style={riskListStyle}>
            <strong>Attention:</strong>
            <ul>
              {risks.map((r) => (
                <li key={r.phase}>
                  {r.phase} dominated workflow (
                  {r.percent.toFixed(1)}%)
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

/* ===============================
   STYLES
   =============================== */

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
  color: "var(--text-primary)",
  borderBottom: "1px solid var(--border-subtle)",
};

const efficiencyBox = {
  display: "flex",
  justifyContent: "space-between",
  padding: "10px 14px",
  borderBottom: "1px solid var(--border-subtle)",
};

const efficiencyScoreStyle = {
  fontSize: "0.9rem",
  fontWeight: 600,
  color: "var(--text-primary)",
};

const efficiencyGradeStyle = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
};

const safeBannerStyle = {
  padding: "8px 14px",
  fontSize: "0.85rem",
  background: "#1f3d2b",
  color: "#7CFFA5",
  borderBottom: "1px solid var(--border-subtle)",
};

const riskBannerStyle = {
  padding: "8px 14px",
  fontSize: "0.85rem",
  background: "#3d1f1f",
  color: "#ff8a8a",
  borderBottom: "1px solid var(--border-subtle)",
};

const tableStyle = { width: "100%", borderCollapse: "collapse" };

const thStyle = {
  padding: "10px 14px",
  textAlign: "left",
  fontSize: "0.8rem",
  fontWeight: 600,
  color: "var(--text-muted)",
  borderBottom: "1px solid var(--border-subtle)",
};

const tdStyle = {
  padding: "10px 14px",
  fontSize: "0.85rem",
  color: "var(--text-primary)",
  borderBottom: "1px solid var(--border-subtle)",
};

const riskRowStyle = {
  background: "rgba(255, 90, 90, 0.08)",
};

const riskListStyle = {
  padding: "10px 14px",
  fontSize: "0.85rem",
  color: "#ffb4b4",
};
