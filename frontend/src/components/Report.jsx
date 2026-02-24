import { useState, useEffect } from "react";
import { clinicalReasons } from "../data/clinicalReasons";

export default function Report({ videoName }) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");
  const [prolongedPhases, setProlongedPhases] = useState([]);

  useEffect(() => {
    if (!videoName) return;
    
    // Fetch dashboard data to get phase comparisons
    fetch("http://localhost:8000/dashboard/summary")
      .then(res => res.json())
      .then(data => {
        if (data.current_phase_durations && data.average_phase_durations) {
          const prolonged = [];
          Object.keys(data.current_phase_durations).forEach(phase => {
            const current = data.current_phase_durations[phase];
            const avg = data.average_phase_durations[phase];
            if (avg > 0) {
              const diff = ((current - avg) / avg) * 100;
              if (diff > 15) { // More than 15% longer
                prolonged.push({ phase, diff });
              }
            }
          });
          setProlongedPhases(prolonged);
        }
      })
      .catch(console.error);
  }, [videoName]);

  const downloadReport = async () => {
    if (!videoName) return;
    
    setDownloading(true);
    setError("");
    
    try {
      const res = await fetch(`http://127.0.0.1:8000/report/generate/${videoName}`);
      
      if (!res.ok) {
        throw new Error("Failed to generate report");
      }
      
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${videoName}_surgical_report.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || "Failed to download report");
    } finally {
      setDownloading(false);
    }
  };

  if (!videoName) {
    return (
      <div style={emptyState}>
        Run a prediction to generate a surgical report.
      </div>
    );
  }

  return (
    <div style={gridLayout}>
      {/* LEFT - Download Section */}
      <div style={leftPanel}>
        <h2 style={title}>Surgical Report</h2>
        
        <div style={infoBox}>
          <h3 style={infoTitle}>Report Contents</h3>
          <ul style={listStyle}>
            <li>✓ Surgery summary and metadata</li>
            <li>✓ Phase distribution table and chart</li>
            <li>✓ Workflow risk alerts</li>
            <li>✓ Efficiency scoring and rating</li>
            <li>✓ Relative efficiency analysis</li>
            <li>✓ Surgeon performance comparison</li>
            <li>✓ Efficiency trend visualization</li>
            <li>✓ AI-generated insights</li>
          </ul>
        </div>

        <button
          onClick={downloadReport}
          disabled={downloading}
          style={{
            ...downloadButton,
            opacity: downloading ? 0.6 : 1,
            cursor: downloading ? "not-allowed" : "pointer",
          }}
        >
          {downloading ? "Generating Report..." : "Download Surgical Report"}
        </button>
        
        {error && <p style={errorStyle}>{error}</p>}
      </div>

      {/* RIGHT - Clinical Insights */}
      <div style={rightPanel}>
        <h2 style={title}>Clinical Insights</h2>
        
        {prolongedPhases.length === 0 ? (
          <div style={noInsights}>
            All phases completed within expected timeframes.
          </div>
        ) : (
          <div style={insightsContainer}>
            {prolongedPhases.map((item, i) => {
              const normalizedPhase = item.phase.toLowerCase();
              const clinical = clinicalReasons[normalizedPhase];
              
              if (!clinical) return null;
              
              return (
                <div key={i} style={insightCard}>
                  <div style={insightHeader}>
                    <span style={insightTitle}>{clinical.title}</span>
                  </div>
                  <div style={insightDiff}>
                    {item.diff.toFixed(0)}% longer than average
                  </div>
                  <div style={reasonsTitle}>Possible reasons:</div>
                  <ul style={reasonsList}>
                    {clinical.reasons.map((reason, j) => (
                      <li key={j}>{reason}</li>
                    ))}
                  </ul>
                  {clinical.note && (
                    <div style={noteStyle}>{clinical.note}</div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

const gridLayout = {
  display: "grid",
  gridTemplateColumns: "1fr 1.5fr",
  gap: "1.5rem",
};

const leftPanel = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.5rem",
};

const rightPanel = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.5rem",
  maxHeight: "calc(100vh - 200px)",
  overflowY: "auto",
};

const container = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.5rem",
  maxWidth: "600px",
  margin: "0 auto",
};

const title = {
  fontSize: "1.3rem",
  fontWeight: 600,
  marginBottom: "1.2rem",
  color: "var(--text-primary)",
};

const infoBox = {
  background: "#1a1d24",
  border: "1px solid var(--border-subtle)",
  borderRadius: "8px",
  padding: "1rem",
  marginBottom: "1.5rem",
};

const infoTitle = {
  fontSize: "0.95rem",
  fontWeight: 600,
  marginBottom: "0.8rem",
  color: "var(--text-primary)",
};

const listStyle = {
  fontSize: "0.85rem",
  lineHeight: "1.8",
  color: "var(--text-secondary)",
  paddingLeft: "1.2rem",
};

const downloadButton = {
  width: "100%",
  padding: "12px 18px",
  borderRadius: "8px",
  border: "none",
  background: "var(--accent)",
  color: "#fff",
  fontSize: "0.95rem",
  fontWeight: 600,
};

const errorStyle = {
  marginTop: "0.8rem",
  fontSize: "0.85rem",
  color: "#f87171",
  textAlign: "center",
};

const emptyState = {
  padding: "2rem",
  textAlign: "center",
  color: "var(--text-muted)",
};

const insightsContainer = {
  display: "flex",
  flexDirection: "column",
  gap: "1rem",
};

const insightCard = {
  background: "#1a1d24",
  border: "1px solid var(--border-subtle)",
  borderRadius: "8px",
  padding: "1rem",
};

const insightHeader = {
  display: "flex",
  alignItems: "center",
  gap: "0.5rem",
  marginBottom: "0.5rem",
};

const insightIcon = {
  fontSize: "1.2rem",
};

const insightTitle = {
  fontSize: "0.95rem",
  fontWeight: 600,
  color: "var(--text-primary)",
};

const insightDiff = {
  fontSize: "0.8rem",
  color: "#f87171",
  marginBottom: "0.8rem",
};

const reasonsTitle = {
  fontSize: "0.85rem",
  fontWeight: 600,
  color: "var(--text-secondary)",
  marginBottom: "0.4rem",
};

const reasonsList = {
  fontSize: "0.8rem",
  lineHeight: "1.6",
  color: "var(--text-secondary)",
  paddingLeft: "1.2rem",
  margin: 0,
};

const noteStyle = {
  fontSize: "0.8rem",
  color: "#facc15",
  marginTop: "0.6rem",
  fontStyle: "italic",
};

const noInsights = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
  fontStyle: "italic",
  padding: "2rem",
  textAlign: "center",
};
