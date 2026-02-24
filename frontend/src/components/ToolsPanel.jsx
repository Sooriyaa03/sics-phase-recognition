import { useState, useEffect } from "react";
import { phaseTools, phaseToolNames } from "../data/phaseTools";
import "./ToolsPanel.css";

export default function ToolsPanel({ currentPhase }) {
  const [tools, setTools] = useState([]);

  useEffect(() => {
    if (!currentPhase) {
      setTools([]);
      return;
    }

    const normalizedPhase = currentPhase.toLowerCase().replace(/\s+/g, "_");
    const toolPrefixes = phaseTools[normalizedPhase] || [];

    if (toolPrefixes.length === 0) {
      setTools([]);
      return;
    }

    const loadTools = async () => {
      const images = import.meta.glob("../assets/tools/*.{png,jpg,jpeg,webp}", { eager: true });
      const loadedTools = [];

      for (const prefix of toolPrefixes) {
        let index = 1;
        while (true) {
          const extensions = ["png", "jpg", "jpeg", "webp"];
          let found = false;
          
          for (const ext of extensions) {
            const path = `../assets/tools/${prefix}_${index}.${ext}`;
            if (images[path]) {
              loadedTools.push({
                name: prefix.replace(/_/g, " "),
                src: images[path].default,
              });
              found = true;
              break;
            }
          }
          
          if (found) {
            index++;
          } else {
            break;
          }
        }
      }

      setTools(loadedTools);
    };

    loadTools();
  }, [currentPhase]);

  const normalizedPhase = currentPhase?.toLowerCase().replace(/\s+/g, "_");
  const toolNames = phaseToolNames[normalizedPhase] || [];

  return (
    <div style={container}>
      <div style={header}>Tools in Use</div>

      {toolNames.length > 0 && (
        <div style={tagsContainer}>
          {toolNames.map((name, i) => (
            <span key={i} style={tag}>{name}</span>
          ))}
        </div>
      )}

      {tools.length === 0 ? (
        <div style={emptyState}>No tool images available</div>
      ) : (
        <div style={grid}>
          {tools.map((tool, i) => (
            <div key={i} style={card}>
              <img src={tool.src} alt={tool.name} style={image} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const container = {
  display: "flex",
  flexDirection: "column",
  gap: "0.8rem",
};

const header = {
  fontSize: "0.95rem",
  fontWeight: 600,
  color: "var(--text-primary)",
  paddingBottom: "0.6rem",
  borderBottom: "1px solid var(--border-subtle)",
};

const count = {
  fontSize: "0.75rem",
  color: "var(--text-muted)",
};

const tagsContainer = {
  display: "flex",
  flexWrap: "wrap",
  gap: "0.5rem",
  marginBottom: "0.8rem",
};

const tag = {
  padding: "4px 10px",
  background: "#2a2d34",
  border: "1px solid var(--border-subtle)",
  borderRadius: "6px",
  fontSize: "0.75rem",
  color: "var(--text-secondary)",
  whiteSpace: "nowrap",
};

const grid = {
  display: "grid",
  gridTemplateColumns: "repeat(2, 1fr)",
  gap: "0.8rem",
};

const card = {
  background: "#1e2026",
  border: "1px solid var(--border-subtle)",
  borderRadius: "8px",
  padding: "0.8rem",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  transition: "transform 0.2s",
  animation: "fadeIn 0.3s ease-in",
};

const image = {
  width: "100%",
  height: "80px",
  objectFit: "contain",
  borderRadius: "4px",
};

const emptyState = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
  fontStyle: "italic",
  padding: "1rem 0",
};
