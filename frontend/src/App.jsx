// src/App.jsx
import { useState, useMemo, useRef } from "react";

import Header from "./components/Header";
import AnimatedSection from "./components/AnimatedSection";
import FileUpload from "./components/FileUpload";
import VideoPlayerWithPhases from "./components/VideoPlayerWithPhases";
import PhaseTimeline from "./components/PhaseTimeline";
import PredictionResult from "./components/PredictionResult";
import LLMAssistant from "./components/LLMAssistant";
import ToolsPanel from "./components/ToolsPanel";
import Dashboard from "./components/Dashboard";
import Report from "./components/Report";
import AdminPanel from "./components/AdminPanel";

export default function App() {
  const [result, setResult] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);
  const [activeTab, setActiveTab] = useState("home");
  const [currentPhase, setCurrentPhase] = useState(null);

  const videoRef = useRef(null);

  const llmContext = useMemo(() => {
    if (!result) return null;

    const phaseCounts = {};
    result.predictions.forEach((p) => {
      phaseCounts[p] = (phaseCounts[p] || 0) + 1;
    });

    return {
      surgery_type: "SICS",
      fps: 15,
      total_frames: result.num_frames,
      phases: Object.entries(phaseCounts).map(
        ([name, frames]) => ({ name, frames })
      ),
    };
  }, [result]);

  const handleJumpToTime = (seconds) => {
    if (videoRef.current) {
      videoRef.current.jumpToTime(seconds);
    }
  };

  return (
    <>
      <Header />

      <div style={pageWrapper}>

        {/* 🔷 TAB SWITCHER */}
        <div style={tabsContainer}>
          <button
            style={activeTab === "home" ? activeTabStyle : tabStyle}
            onClick={() => setActiveTab("home")}
          >
            Home
          </button>
          <button
            style={activeTab === "analytics" ? activeTabStyle : tabStyle}
            onClick={() => setActiveTab("analytics")}
          >
            Analytics
          </button>
          <button
            style={activeTab === "report" ? activeTabStyle : tabStyle}
            onClick={() => setActiveTab("report")}
          >
            Report
          </button>
          <button
            style={activeTab === "admin" ? activeTabStyle : tabStyle}
            onClick={() => setActiveTab("admin")}
          >
            Admin
          </button>
        </div>

        {/* ================= HOME TAB ================= */}
        <div style={{...topGrid, display: activeTab === "home" ? "grid" : "none"}}>
          {/* LEFT */}
          <section style={leftPanel}>
            <AnimatedSection>
              <FileUpload
                onResult={(res, file) => {
                  setResult(res);
                  setVideoUrl(URL.createObjectURL(file));
                }}
              />
            </AnimatedSection>

            {videoUrl && result && (
              <AnimatedSection>
                <VideoPlayerWithPhases
                  ref={videoRef}
                  videoUrl={videoUrl}
                  predictions={result.predictions}
                  fps={15}
                  onPhaseChange={setCurrentPhase}
                />
              </AnimatedSection>
            )}

            {result && (
              <AnimatedSection>
                <PhaseTimeline
                  predictions={result.predictions}
                  onJump={handleJumpToTime}
                />
              </AnimatedSection>
            )}

            {result && (
              <AnimatedSection>
                <PredictionResult result={result} />
              </AnimatedSection>
            )}
          </section>

          {/* RIGHT — TOOLS + LLM */}
          <aside style={rightPanel}>
            {result && (
              <div style={rightCard}>
                <ToolsPanel currentPhase={currentPhase} />
              </div>
            )}
            
            <div style={rightCard}>
              {llmContext ? (
                <LLMAssistant predictions={result?.predictions} />
              ) : (
                <div style={emptyAssistant}>
                  Upload a video and run prediction to enable the AI assistant.
                </div>
              )}
            </div>
          </aside>
        </div>

        {/* ================= ANALYTICS TAB ================= */}
        <section style={{...bottomPanel, display: activeTab === "analytics" ? "block" : "none"}}>
          {result ? (
            <AnimatedSection>
              <Dashboard />
            </AnimatedSection>
          ) : (
            <div style={emptyAnalytics}>
              Run a prediction to view analytics.
            </div>
          )}
        </section>

        {/* ================= REPORT TAB ================= */}
        <section style={{...bottomPanel, display: activeTab === "report" ? "block" : "none"}}>
          <AnimatedSection>
            <Report videoName={result?.video_name} />
          </AnimatedSection>
        </section>

        {/* ================= ADMIN TAB ================= */}
        <section style={{...bottomPanel, display: activeTab === "admin" ? "block" : "none"}}>
          <AnimatedSection>
            <AdminPanel />
          </AnimatedSection>
        </section>
      </div>
    </>
  );
}

/* ================= STYLES ================= */

const pageWrapper = {
  maxWidth: "1400px",
  margin: "0 auto",
  padding: "1.6rem 1.5rem",
  display: "flex",
  flexDirection: "column",
  gap: "1.6rem",
};

/* Tabs */
const tabsContainer = {
  display: "flex",
  gap: "0.8rem",
};

const tabStyle = {
  padding: "0.5rem 1.2rem",
  borderRadius: "8px",
  border: "1px solid var(--border-subtle)",
  background: "transparent",
  cursor: "pointer",
  fontWeight: 500,
};

const activeTabStyle = {
  ...tabStyle,
  background: "var(--accent)",
  color: "#fff",
  border: "none",
};

/* Layout */
const topGrid = {
  display: "grid",
  gridTemplateColumns: "2fr 1.1fr",
  gap: "1.8rem",
  alignItems: "stretch",
};

const leftPanel = {
  display: "flex",
  flexDirection: "column",
  gap: "1.4rem",
};

const rightPanel = {
  display: "flex",
  flexDirection: "column",
  gap: "1.4rem",
};

const rightCard = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.2rem",
  display: "flex",
  flexDirection: "column",
  minHeight: "300px",
  maxHeight: "calc(100vh - 100px)",
};

const bottomPanel = {
  width: "100%",
};

const emptyAssistant = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
};

const emptyAnalytics = {
  padding: "2rem",
  textAlign: "center",
  color: "var(--text-muted)",
};