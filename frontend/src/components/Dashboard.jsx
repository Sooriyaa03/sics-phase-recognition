import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip,
  ResponsiveContainer, LineChart, Line,
  CartesianGrid, Legend, Cell
} from "recharts";
import Scorecard from "./Scorecard";
import TrainerDashboard from "./TrainerDashboard";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [innerTab, setInnerTab] = useState("analytics");

  useEffect(() => {
    fetch("http://localhost:8000/dashboard/summary")
      .then(res => res.json())
      .then(setData)
      .catch(console.error);
  }, []);

  const handleAddToAverage = async () => {
    if (!data || !data.current_video_name) return;
    
    try {
      await fetch("http://localhost:8000/surgery/toggle-average", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          video_name: data.current_video_name,
          surgeon: data.current_surgeon || "Unknown",
          predictions: data.current_predictions || [],
          phases: data.current_phases || [],
          total_frames: data.current_total_frames || 0,
          efficiency_score: data.current_efficiency || 0,
        }),
      });
      
      // Refresh data
      const res = await fetch("http://localhost:8000/dashboard/summary");
      const newData = await res.json();
      setData(newData);
    } catch (err) {
      console.error("Failed to add to average:", err);
    }
  };

  if (!data || data.message) {
    return <div style={empty}>No surgeries recorded yet</div>;
  }

  /* --------------------------
     Summary Stats
  -------------------------- */
  const relativeEff = data.relative_efficiency || 100;
  const totalFrames = data.current_total_frames || 0;
  const avgFrames = data.average_total_frames || 0;
  
  // Calculate duration from latest surgery if available
  let duration = 0;
  let avgDuration = 0;
  
  if (data.current_phase_durations) {
    duration = Math.floor(Object.values(data.current_phase_durations).reduce((a, b) => a + b, 0) / 15);
  }
  
  if (data.average_phase_durations) {
    avgDuration = Math.floor(Object.values(data.average_phase_durations).reduce((a, b) => a + b, 0) / 15);
  }
  
  const relativeLabel = relativeEff > 105 ? "↑ Faster than average" : relativeEff < 95 ? "↓ Slower than average" : "≈ Average";
  
  // Phase switch proficiency
  const currentSwitches = data.current_phase_switches || 0;
  const avgSwitches = data.average_phase_switches;
  let switchLabel = "N/A";
  if (avgSwitches) {
    const switchDiff = ((currentSwitches - avgSwitches) / avgSwitches) * 100;
    if (switchDiff > 15) {
      switchLabel = "↑ More switches (less proficient)";
    } else if (switchDiff < -15) {
      switchLabel = "↓ Fewer switches (more proficient)";
    } else {
      switchLabel = "≈ Average proficiency";
    }
  }
  
  // Phase comparisons - ALL phases
  const phaseComparisons = [];
  if (data.current_phase_durations && data.average_phase_durations) {
    Object.keys(data.current_phase_durations).forEach(phase => {
      const current = data.current_phase_durations[phase];
      const avg = data.average_phase_durations[phase];
      if (avg > 0) {
        const diff = ((current - avg) / avg) * 100;
        phaseComparisons.push({ phase, diff, current, avg });
      }
    });
  }
  phaseComparisons.sort((a, b) => Math.abs(b.diff) - Math.abs(a.diff));

  /* --------------------------
     Surgeon Legend + Colors
  -------------------------- */
  const colorPalette = ["#60a5fa","#34d399","#f472b6","#facc15","#a78bfa"];

  const surgeons = data.surgeons.map((name, i) => ({
    name,
    color: colorPalette[i % colorPalette.length]
  }));

  const colorMap = Object.fromEntries(
    surgeons.map(s => [s.name, s.color])
  );

  /* --------------------------
     Phase Comparison Data
  -------------------------- */
  const phaseData = Object.keys(data.average_phase_durations).map(phase => ({
    phase,
    average: data.average_phase_durations[phase],
    current: data.current_phase_durations?.[phase] || 0
  }));

  /* --------------------------
     RELATIVE Efficiency Trend
  -------------------------- */
  const trendData = data.relative_efficiency_trend
    ? data.relative_efficiency_trend.map((v, i) => ({
        case: i + 1,
        efficiency: v,
      }))
    : data.efficiency_trend.map((v, i) => ({
        case: i + 1,
        efficiency: v,
      }));

  /* --------------------------
     Surgeon Relative Efficiency
  -------------------------- */
  const surgeonData = Object.entries(
    data.surgeon_relative_performance || data.surgeon_performance
  ).map(([name, score]) => ({
    surgeon: name,
    efficiency: score
  }));

  return (
    <div style={container}>
      <div style={titleRow}>
        <h2 style={title}>Surgical Analytics</h2>
        <div style={innerTabsRow}>
          {[["analytics","Analytics"],["scorecard","Scorecard"],["trainer","Trainer View"]].map(([k,l]) => (
            <button key={k} style={innerTab===k ? activeInnerTab : innerTabBtn} onClick={() => setInnerTab(k)}>{l}</button>
          ))}
        </div>
        {data?.current_video_name && !data?.current_included_in_average && innerTab === "analytics" && (
          <button onClick={handleAddToAverage} style={addButton}>Add to Average</button>
        )}
      </div>

      {/* ================= SCORECARD TAB ================= */}
      {innerTab === "scorecard" && (
        <Scorecard scorecard={data?.scorecard} surgeonName={data?.current_surgeon} />
      )}

      {/* ================= TRAINER TAB ================= */}
      {innerTab === "trainer" && (
        <TrainerDashboard />
      )}

      {/* ================= ANALYTICS TAB ================= */}
      {innerTab === "analytics" && (<>

      {/* ================= SUMMARY STATS ================= */}
      <div style={summaryGrid}>
        <div style={statCard}>
          <div style={statLabel}>Relative Efficiency</div>
          <div style={statValue}>{relativeEff}% <span style={statSubtext}>{relativeLabel}</span></div>
        </div>
        
        <div style={statCard}>
          <div style={statLabel}>Duration</div>
          <div style={statValue}>
            {Math.floor(duration / 60)}m {duration % 60}s
            <span style={statSubtext}> (Avg: {Math.floor(avgDuration / 60)}m {avgDuration % 60}s)</span>
          </div>
        </div>
        
        <div style={statCard}>
          <div style={statLabel}>Phase Switches (Proficiency)</div>
          <div style={{
            ...statValue,
            color: avgSwitches && currentSwitches > avgSwitches * 1.15 ? "#f87171" : "var(--text-primary)"
          }}>
            {currentSwitches}
            {avgSwitches && <span style={statSubtext}> (Avg: {avgSwitches})</span>}
          </div>
          <div style={statSubtext}>{switchLabel}</div>
        </div>
      </div>

      {/* ================= PHASE INSIGHTS ================= */}
      {phaseComparisons.length > 0 && (
        <div style={insightsCard}>
          <div style={insightsTitle}>Phase Performance vs Average</div>
          {phaseComparisons.map((item, i) => {
            const icon = Math.abs(item.diff) > 20 ? (item.diff > 0 ? "🔴" : "🟢") : Math.abs(item.diff) > 10 ? "🟡" : "🟢";
            const text = Math.abs(item.diff) < 5
              ? `${item.phase.replace(/_/g, " ")} within optimal range`
              : item.diff > 0 
              ? `${item.phase.replace(/_/g, " ")} took ${Math.abs(item.diff).toFixed(0)}% longer than average`
              : `${item.phase.replace(/_/g, " ")} was ${Math.abs(item.diff).toFixed(0)}% faster than average`;
            return (
              <div key={i} style={insightItem}>
                {icon} {text}
              </div>
            );
          })}
        </div>
      )}

      {/* ⭐ RELATIVE EFFICIENCY */}
      <div style={effBox}>
        Overall Performance: <strong>{data.relative_efficiency ?? "--"}%</strong>
      </div>

      {/* Surgeon legend */}
      <div style={legendRow}>
        {surgeons.map(s => (
          <div key={s.name} style={legendItem}>
            <span style={{...dot, background:s.color}}></span>
            {s.name}
          </div>
        ))}
      </div>

      {/* ================= ROW 2 ================= */}
      <div style={grid2}>
        <div style={card}>
          <h3 style={cardTitle}>Phase Duration Comparison</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={phaseData}>
              <CartesianGrid stroke="#2a2d34" />
              <XAxis dataKey="phase" stroke="#9ca3af" />
              <YAxis stroke="#9ca3af" />
              <Tooltip />
              <Legend />
              <Bar dataKey="average" fill="#60a5fa" />
              <Bar dataKey="current" fill="#34d399" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div style={card}>
          <h3 style={cardTitle}>Workflow Pattern Comparison</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={phaseData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a2d34" />
              <XAxis dataKey="phase" stroke="#9ca3af"/>
              <YAxis stroke="#9ca3af"/>
              <Tooltip />
              <Legend/>
              <Line type="monotone" dataKey="average" stroke="#60a5fa" strokeWidth={3}/>
              <Line type="monotone" dataKey="current" stroke="#34d399" strokeWidth={3}/>
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ================= ROW 3 ================= */}
      <div style={grid2}>
        {/* Surgeon Efficiency */}
        <div style={card}>
          <h3 style={cardTitle}>Surgeon Relative Efficiency</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={surgeonData}>
              <CartesianGrid stroke="#2a2d34" />
              <XAxis dataKey="surgeon" stroke="#9ca3af"/>
              <YAxis domain={[0,120]} stroke="#9ca3af"/>
              <Tooltip />
              <Bar dataKey="efficiency">
                {surgeonData.map((entry, index) => (
                  <Cell
                    key={index}
                    fill={colorMap[entry.surgeon] || "#8884d8"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Relative Efficiency Trend */}
        <div style={card}>
          <h3 style={cardTitle}>Relative Efficiency Trend</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a2d34" />
              <XAxis dataKey="case" stroke="#9ca3af"/>
              <YAxis domain={[0,120]} stroke="#9ca3af"/>
              <Tooltip />
              <Line
                type="monotone"
                dataKey="efficiency"
                stroke="#f472b6"
                strokeWidth={3}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
      </>)}
    </div>
  );
}

/* styles */
const container = { display:"flex", flexDirection:"column", gap:"1.4rem" };
const titleRow = { display:"flex", justifyContent:"space-between", alignItems:"center", flexWrap:"wrap", gap:"0.6rem" };
const title = { fontSize:"1.1rem", fontWeight:600 };

const innerTabsRow = { display:"flex", gap:"0.4rem" };
const innerTabBtn = {
  padding: "4px 12px", borderRadius: "6px", fontSize: "0.82rem",
  border: "1px solid var(--border-subtle)", background: "transparent",
  cursor: "pointer", color: "var(--text-secondary)",
};
const activeInnerTab = { ...innerTabBtn, background: "var(--accent)", color: "#fff", border: "none" };

const addButton = {
  padding: "8px 16px",
  fontSize: "0.85rem",
  borderRadius: "8px",
  border: "none",
  background: "var(--accent)",
  color: "#fff",
  cursor: "pointer",
  fontWeight: 600,
};

const summaryGrid = {
  display: "grid",
  gridTemplateColumns: "repeat(3, 1fr)",
  gap: "1rem",
};

const statCard = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "10px",
  padding: "1rem",
};

const statLabel = {
  fontSize: "0.8rem",
  color: "var(--text-muted)",
  marginBottom: "0.4rem",
};

const statValue = {
  fontSize: "1.4rem",
  fontWeight: 600,
  color: "var(--text-primary)",
};

const statBadge = {
  fontSize: "0.85rem",
  fontWeight: 500,
  color: "var(--text-secondary)",
};

const statSubtext = {
  fontSize: "0.85rem",
  fontWeight: 400,
  color: "var(--text-muted)",
};

const insightsCard = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "10px",
  padding: "1rem",
};

const insightsTitle = {
  fontSize: "0.9rem",
  fontWeight: 600,
  marginBottom: "0.8rem",
  color: "var(--text-primary)",
};

const insightItem = {
  fontSize: "0.85rem",
  color: "var(--text-secondary)",
  padding: "0.4rem 0",
};

const effBox = { fontWeight:600 };
const legendRow = { display:"flex", gap:"1rem", flexWrap:"wrap" };
const legendItem = { display:"flex", alignItems:"center", gap:"6px" };
const dot = { width:10, height:10, borderRadius:"50%" };
const grid2 = { display:"grid", gridTemplateColumns:"1fr 1fr", gap:"1rem" };
const card = {
  background:"var(--bg-panel)",
  border:"1px solid var(--border-subtle)",
  borderRadius:"12px",
  padding:"1rem"
};
const cardTitle = { marginBottom:"0.6rem" };
const empty = { color:"var(--text-muted)" };