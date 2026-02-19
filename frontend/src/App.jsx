// src/App.jsx
import { useState, useMemo, useRef } from "react";

import Header from "./components/Header";
import AnimatedSection from "./components/AnimatedSection";
import FileUpload from "./components/FileUpload";
import VideoPlayerWithPhases from "./components/VideoPlayerWithPhases";
import PhaseTimeline from "./components/PhaseTimeline"; // ✅ FIXED
import PredictionResult from "./components/PredictionResult";
import LLMAssistant from "./components/LLMAssistant";

export default function App() {
  const [result, setResult] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);

  // 🎯 reference to control video playback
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

  // 🎯 timeline click → jump video
  const handleJumpToTime = (seconds) => {
    if (videoRef.current) {
      videoRef.current.jumpToTime(seconds); // ✅ IMPORTANT
    }
  };

  return (
    <>
      <Header />

      <div style={pageLayout}>
        {/* LEFT PANEL */}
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
                ref={videoRef}   // ✅ FIXED
                videoUrl={videoUrl}
                predictions={result.predictions}
                fps={15}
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

        {/* RIGHT PANEL */}
        <aside style={rightPanel}>
          <AnimatedSection>
            <div style={rightCard}>
              {llmContext ? (
                <LLMAssistant predictions={result?.predictions} />
              ) : (
                <div style={emptyAssistant}>
                  Upload a video and run prediction to enable the AI assistant.
                </div>
              )}
            </div>
          </AnimatedSection>
        </aside>
      </div>
    </>
  );
}

/* layout styles unchanged */
const pageLayout = {
  display: "grid",
  gridTemplateColumns: "2fr 1.1fr",
  gap: "1.8rem",
  maxWidth: "1400px",
  margin: "0 auto",
  padding: "1.6rem 1.5rem",
};

const leftPanel = {
  display: "flex",
  flexDirection: "column",
  gap: "1.4rem",
};

const rightPanel = {
  position: "sticky",
  top: "1.2rem",
  alignSelf: "flex-start",
};

const rightCard = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.2rem",
};

const emptyAssistant = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
};
