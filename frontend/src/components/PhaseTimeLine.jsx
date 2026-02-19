// src/components/PhaseTimeline.jsx
import { useMemo } from "react";
import { PHASE_COLORS } from "../utils/phaseColors";

const FPS = 15;

function framesToMinSec(frames) {
  const totalSeconds = Math.round(frames / FPS);
  return {
    minutes: Math.floor(totalSeconds / 60),
    seconds: totalSeconds % 60,
  };
}

function formatPhase(phase) {
  return phase.replace(/_/g, " ");
}

function compressTimeline(predictions) {
  if (!predictions?.length) return [];

  const segments = [];
  let start = 0;

  for (let i = 1; i <= predictions.length; i++) {
    if (i === predictions.length || predictions[i] !== predictions[start]) {
      segments.push({
        phase: predictions[start],
        length: i - start,
        startFrame: start,
      });
      start = i;
    }
  }
  return segments;
}

export default function PhaseTimeline({ predictions, onJump }) {
  const segments = useMemo(
    () => compressTimeline(predictions),
    [predictions]
  );

  if (!predictions?.length) return null;

  const totalTime = framesToMinSec(predictions.length);

  return (
    <div style={cardStyle}>
      <div style={headerStyle}>
        Phase Timeline — {totalTime.minutes}m {totalTime.seconds}s · Segments: {segments.length}
      </div>

      <div style={timelineTrack}>
        {segments.map((seg, i) => {
          const t = framesToMinSec(seg.length);
          const jumpSeconds = seg.startFrame / FPS;

          return (
            <div
              key={i}
              title={`${formatPhase(seg.phase)} — ${t.minutes}m ${t.seconds}s`}
              onClick={() => onJump && onJump(jumpSeconds)}
              style={{
                flex: seg.length,
                backgroundColor:
                  PHASE_COLORS[seg.phase] || "var(--accent)",
                borderRadius: "6px",
                cursor: "pointer",
                opacity: 0.9,
              }}
            />
          );
        })}
      </div>
    </div>
  );
}

const cardStyle = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "0.9rem 1rem",
};

const headerStyle = {
  marginBottom: "0.6rem",
  fontWeight: 600,
  fontSize: "0.85rem",
};

const timelineTrack = {
  display: "flex",
  gap: "4px",
  height: "28px",
  padding: "5px",
  borderRadius: "8px",
  background: "var(--bg-panel-2)",
};
