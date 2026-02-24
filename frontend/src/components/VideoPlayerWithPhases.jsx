// src/components/VideoPlayerWithPhases.jsx
import {
  useRef,
  useState,
  useEffect,
  forwardRef,
  useImperativeHandle,
} from "react";

/**
 * Video player with live phase overlay
 * + exposes jumpToTime(seconds) for timeline control
 */
const VideoPlayerWithPhases = forwardRef(function VideoPlayerWithPhases(
  { videoUrl, predictions, fps = 15, onPhaseChange },
  ref
) {
  const videoRef = useRef(null);
  const [currentPhase, setCurrentPhase] = useState("Loading...");

  // ✅ expose method to parent
  useImperativeHandle(ref, () => ({
    jumpToTime: (seconds) => {
      if (videoRef.current) {
        videoRef.current.currentTime = seconds;
        videoRef.current.play(); // ▶ auto-play after jump
      }
    },
  }));

  useEffect(() => {
    if (!videoRef.current || !predictions?.length) return;

    const video = videoRef.current;

    const updatePhase = () => {
      const frameIndex = Math.floor(video.currentTime * fps);
      if (frameIndex < predictions.length) {
        const phase = predictions[frameIndex];
        setCurrentPhase(phase);
        if (onPhaseChange) onPhaseChange(phase);
      }
    };

    video.addEventListener("timeupdate", updatePhase);
    return () => video.removeEventListener("timeupdate", updatePhase);
  }, [predictions, fps, onPhaseChange]);

  return (
    <div style={cardStyle}>
      <div style={{ position: "relative" }}>
        <video
          ref={videoRef}
          src={videoUrl}
          controls
          width="100%"
          style={videoStyle}
        />

        <div style={overlayStyle}>
          Phase · {currentPhase.replace(/_/g, " ")}
        </div>
      </div>
    </div>
  );
});

export default VideoPlayerWithPhases;

/* styles unchanged */
const cardStyle = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "0.9rem",
  boxShadow: "var(--shadow-soft)",
};

const videoStyle = {
  width: "100%",
  borderRadius: "8px",
  background: "#000",
};

const overlayStyle = {
  position: "absolute",
  bottom: "12px",
  left: "12px",
  padding: "6px 12px",
  borderRadius: "6px",
  background: "#20232a",
  border: "1px solid var(--border-subtle)",
  color: "var(--text-primary)",
  fontSize: "0.8rem",
  fontWeight: 500,
};
