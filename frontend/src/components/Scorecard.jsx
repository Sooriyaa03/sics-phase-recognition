const LEVEL_CONFIG = {
  Advanced:     { color: "#4ade80", bg: "#16a34a22", icon: "🥇" },
  Intermediate: { color: "#fbbf24", bg: "#ca8a0422", icon: "🥈" },
  Beginner:     { color: "#f87171", bg: "#dc262622", icon: "🥉" },
};

function ScoreBar({ value, max = 100, color = "#60a5fa" }) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  return (
    <div style={barTrack}>
      <div style={{ ...barFill, width: `${pct}%`, background: color }} />
    </div>
  );
}

function ScoreRing({ value, color }) {
  const r = 28, circ = 2 * Math.PI * r;
  const dash = (value / 100) * circ;
  return (
    <svg width={70} height={70} style={{ transform: "rotate(-90deg)" }}>
      <circle cx={35} cy={35} r={r} fill="none" stroke="#2a2d34" strokeWidth={6} />
      <circle cx={35} cy={35} r={r} fill="none" stroke={color} strokeWidth={6}
        strokeDasharray={`${dash} ${circ}`} strokeLinecap="round" />
      <text x={35} y={39} textAnchor="middle"
        style={{ fill: color, fontSize: 13, fontWeight: 700, transform: "rotate(90deg)", transformOrigin: "35px 35px" }}>
        {value}
      </text>
    </svg>
  );
}

export default function Scorecard({ scorecard, surgeonName }) {
  if (!scorecard) {
    return (
      <div style={emptyBox}>
        Not enough baseline data to generate a scorecard. Add surgeries to the average first.
      </div>
    );
  }

  const level = LEVEL_CONFIG[scorecard.skill_level] || LEVEL_CONFIG.Beginner;

  const phaseEntries = Object.entries(scorecard.phase_scores)
    .filter(([, v]) => v.score !== null)
    .sort((a, b) => a[1].score - b[1].score); // worst first

  return (
    <div style={container}>

      {/* ── Header ── */}
      <div style={header}>
        <div>
          <div style={headerLabel}>Trainee Evaluation Scorecard</div>
          {surgeonName && <div style={headerName}>{surgeonName}</div>}
        </div>
        <div style={{ ...ratingBadge, background: level.bg, color: level.color }}>
          {level.icon} Final Rating: {scorecard.skill_level} Surgeon
        </div>
      </div>

      {/* ── Score rings row ── */}
      <div style={ringsRow}>
        <div style={ringCard}>
          <ScoreRing value={scorecard.skill_score} color={level.color} />
          <div style={ringLabel}>Skill Score</div>
        </div>
        <div style={ringCard}>
          <ScoreRing value={scorecard.efficiency_score} color="#60a5fa" />
          <div style={ringLabel}>Efficiency</div>
        </div>
        <div style={ringCard}>
          <ScoreRing value={scorecard.workflow_smoothness} color="#a78bfa" />
          <div style={ringLabel}>Smoothness</div>
        </div>
        <div style={ringCard}>
          <ScoreRing value={scorecard.order_score} color="#34d399" />
          <div style={ringLabel}>Phase Order</div>
        </div>
      </div>

      {/* ── Phase-wise performance ── */}
      <div style={section}>
        <div style={sectionTitle}>Phase-wise Performance</div>
        <div style={phaseList}>
          {phaseEntries.map(([key, p]) => {
            const barColor = p.score >= 80 ? "#4ade80" : p.score >= 55 ? "#fbbf24" : "#f87171";
            return (
              <div key={key} style={phaseRow}>
                <div style={phaseName}>{p.label}</div>
                <div style={phaseBarWrap}>
                  <ScoreBar value={p.score} color={barColor} />
                </div>
                <div style={{ ...phaseScore, color: barColor }}>{p.score}%</div>
                <div style={{ ...deviationTag, ...(p.deviation_pct > 0 ? deviationSlow : deviationFast) }}>
                  {p.deviation_pct > 0 ? `+${p.deviation_pct}%` : `${p.deviation_pct}%`}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ── Weak phases ── */}
      {scorecard.weak_phases.length > 0 && (
        <div style={section}>
          <div style={sectionTitle}>⚠ Weak Phase Identification</div>
          {scorecard.weak_phases.map((wp, i) => (
            <div key={i} style={weakPhaseItem}>
              <span style={weakPhaseLabel}>{wp.label}</span>
              <span style={weakPhaseReason}>{wp.reason}</span>
            </div>
          ))}
        </div>
      )}

      {/* ── Risk indicators ── */}
      {scorecard.risk_indicators.length > 0 && (
        <div style={section}>
          <div style={sectionTitle}>Risk Indicators</div>
          {scorecard.risk_indicators.map((r, i) => (
            <div key={i} style={{ ...riskItem, ...(r.type === "critical" ? riskCritical : riskWarning) }}>
              {r.type === "critical" ? "🔴" : "🟡"} {r.message}
            </div>
          ))}
        </div>
      )}

      {/* ── Summary row ── */}
      <div style={summaryRow}>
        <div style={summaryItem}>
          <span style={summaryVal}>{scorecard.phase_switches}</span>
          <span style={summaryLbl}>Phase Switches</span>
        </div>
        <div style={summaryItem}>
          <span style={summaryVal}>{phaseEntries.length}</span>
          <span style={summaryLbl}>Phases Assessed</span>
        </div>
        <div style={summaryItem}>
          <span style={summaryVal}>{scorecard.weak_phases.length}</span>
          <span style={summaryLbl}>Weak Phases</span>
        </div>
        <div style={summaryItem}>
          <span style={summaryVal}>{scorecard.risk_indicators.length}</span>
          <span style={summaryLbl}>Risk Flags</span>
        </div>
      </div>

    </div>
  );
}

/* ── Styles ─────────────────────────────────────────────────────────────────── */

const container = { display: "flex", flexDirection: "column", gap: "1.2rem" };

const emptyBox = {
  padding: "2rem", textAlign: "center",
  color: "var(--text-muted)", fontSize: "0.88rem",
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
};

const header = {
  display: "flex", justifyContent: "space-between",
  alignItems: "flex-start", flexWrap: "wrap", gap: "0.8rem",
};
const headerLabel = { fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.2rem" };
const headerName = { fontSize: "1.1rem", fontWeight: 700, color: "var(--text-primary)" };
const ratingBadge = {
  padding: "8px 16px", borderRadius: "999px",
  fontWeight: 700, fontSize: "0.9rem",
};

const ringsRow = {
  display: "flex", gap: "1rem", flexWrap: "wrap",
};
const ringCard = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", padding: "1rem",
  display: "flex", flexDirection: "column", alignItems: "center", gap: "0.4rem",
  flex: "1 1 120px",
};
const ringLabel = { fontSize: "0.78rem", color: "var(--text-muted)", textAlign: "center" };

const section = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", padding: "1rem",
  display: "flex", flexDirection: "column", gap: "0.6rem",
};
const sectionTitle = { fontSize: "0.88rem", fontWeight: 600, color: "var(--text-primary)", marginBottom: "0.2rem" };

const phaseList = { display: "flex", flexDirection: "column", gap: "0.5rem" };
const phaseRow = { display: "flex", alignItems: "center", gap: "0.6rem" };
const phaseName = { width: 160, fontSize: "0.8rem", color: "var(--text-secondary)", flexShrink: 0 };
const phaseBarWrap = { flex: 1 };
const phaseScore = { width: 38, fontSize: "0.8rem", fontWeight: 600, textAlign: "right", flexShrink: 0 };
const deviationTag = {
  width: 52, fontSize: "0.72rem", fontWeight: 600,
  borderRadius: "999px", padding: "1px 6px", textAlign: "center", flexShrink: 0,
};
const deviationSlow = { background: "#f8717122", color: "#f87171" };
const deviationFast = { background: "#4ade8022", color: "#4ade80" };

const barTrack = {
  height: 6, borderRadius: 999,
  background: "var(--border-subtle)", overflow: "hidden",
};
const barFill = { height: "100%", borderRadius: 999, transition: "width 0.4s ease" };

const weakPhaseItem = {
  display: "flex", alignItems: "center", gap: "0.8rem",
  padding: "0.5rem 0.8rem", background: "#f8717111",
  borderRadius: "8px", borderLeft: "3px solid #f87171",
};
const weakPhaseLabel = { fontWeight: 600, fontSize: "0.82rem", color: "#f87171", flexShrink: 0 };
const weakPhaseReason = { fontSize: "0.8rem", color: "var(--text-secondary)" };

const riskItem = {
  padding: "0.5rem 0.8rem", borderRadius: "8px",
  fontSize: "0.82rem", borderLeft: "3px solid",
};
const riskCritical = { background: "#f8717111", borderColor: "#f87171", color: "var(--text-secondary)" };
const riskWarning  = { background: "#fbbf2411", borderColor: "#fbbf24", color: "var(--text-secondary)" };

const summaryRow = {
  display: "flex", gap: "1rem", flexWrap: "wrap",
};
const summaryItem = {
  flex: "1 1 80px",
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "10px", padding: "0.8rem",
  display: "flex", flexDirection: "column", alignItems: "center", gap: "0.2rem",
};
const summaryVal = { fontSize: "1.3rem", fontWeight: 700, color: "var(--text-primary)" };
const summaryLbl = { fontSize: "0.72rem", color: "var(--text-muted)" };
