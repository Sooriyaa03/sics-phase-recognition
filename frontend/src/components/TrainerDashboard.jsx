import { useEffect, useState } from "react";
import { LineChart, Line, ResponsiveContainer, Tooltip } from "recharts";

const LEVEL_CONFIG = {
  Advanced:     { color: "#4ade80", bg: "#16a34a22" },
  Intermediate: { color: "#fbbf24", bg: "#ca8a0422" },
  Beginner:     { color: "#f87171", bg: "#dc262622" },
};

function MiniSparkline({ data, color }) {
  if (!data || data.length < 2) return <span style={{ color: "var(--text-muted)", fontSize: "0.78rem" }}>—</span>;
  const chartData = data.map((v, i) => ({ i, v }));
  return (
    <ResponsiveContainer width={80} height={32}>
      <LineChart data={chartData}>
        <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} />
        <Tooltip
          contentStyle={{ background: "#1e2028", border: "none", fontSize: "0.75rem" }}
          formatter={v => [`${v}`, "Score"]}
          labelFormatter={() => ""}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

export default function TrainerDashboard() {
  const [trainees, setTrainees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sortKey, setSortKey] = useState("avg_skill_score");
  const [sortDir, setSortDir] = useState("desc");

  useEffect(() => {
    fetch("http://localhost:8000/admin/trainer-dashboard")
      .then(r => r.json())
      .then(data => { setTrainees(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const handleSort = (key) => {
    if (sortKey === key) setSortDir(d => d === "asc" ? "desc" : "asc");
    else { setSortKey(key); setSortDir("desc"); }
  };

  const sorted = [...trainees].sort((a, b) => {
    const av = a[sortKey] ?? -1, bv = b[sortKey] ?? -1;
    return sortDir === "asc" ? av - bv : bv - av;
  });

  if (loading) return <div style={empty}>Loading trainer dashboard...</div>;
  if (trainees.length === 0) return (
    <div style={empty}>
      No trainee data available. Surgeries need to be recorded first.
    </div>
  );

  const SortIcon = ({ k }) => sortKey === k
    ? <span style={{ marginLeft: 4, opacity: 0.7 }}>{sortDir === "asc" ? "↑" : "↓"}</span>
    : null;

  return (
    <div style={container}>
      <div style={headerRow}>
        <div>
          <div style={titleText}>Trainer Dashboard</div>
          <div style={subtitleText}>{trainees.length} trainees tracked</div>
        </div>
      </div>

      {/* ── Summary cards ── */}
      <div style={summaryGrid}>
        {["Advanced", "Intermediate", "Beginner"].map(level => {
          const cfg = LEVEL_CONFIG[level];
          const count = trainees.filter(t => t.skill_level === level).length;
          return (
            <div key={level} style={{ ...summaryCard, borderColor: cfg.color + "44" }}>
              <div style={{ ...levelDot, background: cfg.color }} />
              <div>
                <div style={{ ...levelCount, color: cfg.color }}>{count}</div>
                <div style={levelLabel}>{level}</div>
              </div>
            </div>
          );
        })}
      </div>

      {/* ── Trainee table ── */}
      <div style={tableWrap}>
        <table style={table}>
          <thead>
            <tr>
              <th style={th}>Trainee</th>
              <th style={{ ...th, cursor: "pointer" }} onClick={() => handleSort("surgery_count")}>
                Surgeries <SortIcon k="surgery_count" />
              </th>
              <th style={{ ...th, cursor: "pointer" }} onClick={() => handleSort("avg_efficiency")}>
                Avg Efficiency <SortIcon k="avg_efficiency" />
              </th>
              <th style={{ ...th, cursor: "pointer" }} onClick={() => handleSort("avg_skill_score")}>
                Skill Score <SortIcon k="avg_skill_score" />
              </th>
              <th style={th}>Level</th>
              <th style={th}>Weak Phase</th>
              <th style={th}>Progress</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((t, i) => {
              const cfg = LEVEL_CONFIG[t.skill_level] || LEVEL_CONFIG.Beginner;
              const progressColor = t.progress == null ? "#9ca3af"
                : t.progress > 5 ? "#4ade80"
                : t.progress < -5 ? "#f87171"
                : "#fbbf24";

              return (
                <tr key={t.surgeon} style={{ ...tr, background: i % 2 === 0 ? "transparent" : "#ffffff04" }}>
                  <td style={{ ...td, fontWeight: 600, color: "var(--text-primary)" }}>
                    {t.surgeon}
                  </td>
                  <td style={td}>{t.surgery_count}</td>
                  <td style={td}>
                    <div style={effBar}>
                      <div style={{ ...effFill, width: `${t.avg_efficiency}%`, background: cfg.color }} />
                      <span style={effLabel}>{t.avg_efficiency}%</span>
                    </div>
                  </td>
                  <td style={{ ...td, fontWeight: 600, color: cfg.color }}>
                    {t.avg_skill_score}
                  </td>
                  <td style={td}>
                    <span style={{ ...levelBadge, background: cfg.bg, color: cfg.color }}>
                      {t.skill_level}
                    </span>
                  </td>
                  <td style={td}>
                    {t.weak_phase ? (
                      <span style={weakTag}>{t.weak_phase}</span>
                    ) : (
                      <span style={{ color: "#4ade80", fontSize: "0.8rem" }}>None identified</span>
                    )}
                  </td>
                  <td style={{ ...td, verticalAlign: "middle" }}>
                    <div style={progressCell}>
                      <MiniSparkline data={t.skill_trend} color={cfg.color} />
                      {t.progress != null && (
                        <span style={{ fontSize: "0.78rem", color: progressColor, fontWeight: 600 }}>
                          {t.progress > 0 ? `+${t.progress}` : t.progress}
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* ── Weak phase breakdown ── */}
      <div style={weakSection}>
        <div style={weakTitle}>Weak Phase Summary</div>
        <div style={weakGrid}>
          {(() => {
            const counts = {};
            trainees.forEach(t => {
              if (t.weak_phase_key) counts[t.weak_phase] = (counts[t.weak_phase] || 0) + 1;
            });
            const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
            if (entries.length === 0) return (
              <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>No weak phases identified across trainees.</div>
            );
            return entries.map(([phase, count]) => (
              <div key={phase} style={weakPhaseCard}>
                <div style={weakPhaseName}>{phase}</div>
                <div style={weakPhaseCount}>{count} trainee{count > 1 ? "s" : ""}</div>
                <div style={weakPhaseBar}>
                  <div style={{ ...weakPhaseBarFill, width: `${(count / trainees.length) * 100}%` }} />
                </div>
              </div>
            ));
          })()}
        </div>
      </div>
    </div>
  );
}

/* ── Styles ─────────────────────────────────────────────────────────────────── */

const container = { display: "flex", flexDirection: "column", gap: "1.4rem" };
const headerRow = { display: "flex", justifyContent: "space-between", alignItems: "flex-start" };
const titleText = { fontSize: "1.1rem", fontWeight: 700, color: "var(--text-primary)" };
const subtitleText = { fontSize: "0.82rem", color: "var(--text-muted)", marginTop: "0.2rem" };
const empty = { padding: "2rem", textAlign: "center", color: "var(--text-muted)", fontSize: "0.88rem" };

const summaryGrid = { display: "flex", gap: "1rem", flexWrap: "wrap" };
const summaryCard = {
  flex: "1 1 120px", background: "var(--bg-panel)",
  border: "1px solid", borderRadius: "12px", padding: "1rem",
  display: "flex", alignItems: "center", gap: "0.8rem",
};
const levelDot = { width: 12, height: 12, borderRadius: "50%", flexShrink: 0 };
const levelCount = { fontSize: "1.6rem", fontWeight: 700 };
const levelLabel = { fontSize: "0.78rem", color: "var(--text-muted)" };

const tableWrap = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", overflow: "hidden",
};
const table = { width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" };
const th = {
  textAlign: "left", padding: "10px 14px", fontSize: "0.75rem",
  color: "var(--text-muted)", borderBottom: "1px solid var(--border-subtle)",
  fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em",
  userSelect: "none",
};
const tr = { borderBottom: "1px solid var(--border-subtle)" };
const td = { padding: "12px 14px", color: "var(--text-secondary)", verticalAlign: "middle" };

const effBar = { position: "relative", height: 6, background: "var(--border-subtle)", borderRadius: 999, width: 100 };
const effFill = { position: "absolute", top: 0, left: 0, height: "100%", borderRadius: 999 };
const effLabel = { position: "absolute", right: -32, top: -5, fontSize: "0.75rem", color: "var(--text-muted)" };

const levelBadge = {
  display: "inline-block", padding: "2px 10px", borderRadius: "999px",
  fontSize: "0.78rem", fontWeight: 600,
};
const weakTag = {
  display: "inline-block", padding: "2px 8px", borderRadius: "6px",
  background: "#f8717122", color: "#f87171", fontSize: "0.78rem", fontWeight: 500,
};
const progressCell = { display: "flex", alignItems: "center", gap: "0.4rem" };

const weakSection = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", padding: "1.2rem",
  display: "flex", flexDirection: "column", gap: "0.8rem",
};
const weakTitle = { fontSize: "0.9rem", fontWeight: 600, color: "var(--text-primary)" };
const weakGrid = { display: "flex", flexDirection: "column", gap: "0.6rem" };
const weakPhaseCard = { display: "flex", alignItems: "center", gap: "1rem" };
const weakPhaseName = { width: 160, fontSize: "0.82rem", color: "var(--text-secondary)", flexShrink: 0 };
const weakPhaseCount = { width: 80, fontSize: "0.78rem", color: "var(--text-muted)", flexShrink: 0 };
const weakPhaseBar = { flex: 1, height: 6, background: "var(--border-subtle)", borderRadius: 999 };
const weakPhaseBarFill = { height: "100%", background: "#f87171", borderRadius: 999 };
