import { useState, useEffect } from "react";
import { predictPhases } from "../api";

function getInitials(name) {
  return name.split(" ").map(w => w[0]).join("").toUpperCase().slice(0, 2);
}

export default function FileUpload({ onResult }) {
  const [file, setFile] = useState(null);
  const [surgeonId, setSurgeonId] = useState("");
  const [profiles, setProfiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("http://localhost:8000/admin/surgeon-profiles")
      .then(r => r.json())
      .then(data => setProfiles(Array.isArray(data) ? data : []))
      .catch(() => setProfiles([]));
  }, []);

  const selectedProfile = profiles.find(p => p.id === surgeonId) || null;

  const handleSubmit = async () => {
    if (!file) return;
    if (!surgeonId) {
      setError("Please select a surgeon");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await predictPhases(file, selectedProfile.name);
      onResult(result, file);
      setSurgeonId("");
    } catch (e) {
      setError(e.message || "Prediction failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={cardStyle}>
      <h3 style={titleStyle}>Upload Surgical Video</h3>

      <input
        type="file"
        accept="video/*"
        onChange={(e) => setFile(e.target.files[0])}
        style={inputStyle}
      />

      {/* Surgeon dropdown */}
      <div style={dropdownWrapper}>
        {profiles.length === 0 ? (
          <div style={noProfilesMsg}>
            No surgeon profiles found. Add one in the Admin panel first.
          </div>
        ) : (
          <>
            <label style={dropdownLabel}>Surgeon</label>
            <div style={selectWrapper}>
              {selectedProfile && (
                <div style={{ ...avatarDot, background: selectedProfile.avatar_color }}>
                  {getInitials(selectedProfile.name)}
                </div>
              )}
              <select
                value={surgeonId}
                onChange={e => setSurgeonId(e.target.value)}
                style={{ ...selectStyle, paddingLeft: selectedProfile ? "2.4rem" : "0.8rem" }}
              >
                <option value="">Select surgeon...</option>
                {profiles.map(p => (
                  <option key={p.id} value={p.id}>{p.name}{p.title ? ` — ${p.title}` : ""}</option>
                ))}
              </select>
            </div>

            {/* Selected surgeon mini-card */}
            {selectedProfile && (
              <div style={surgeonCard}>
                <div style={{ ...avatarLarge, background: selectedProfile.avatar_color }}>
                  {getInitials(selectedProfile.name)}
                </div>
                <div style={surgeonCardInfo}>
                  <div style={surgeonCardName}>{selectedProfile.name}</div>
                  {selectedProfile.title && (
                    <div style={surgeonCardTitle}>{selectedProfile.title}</div>
                  )}
                  {selectedProfile.specialization && (
                    <div style={surgeonCardSpec}>{selectedProfile.specialization}</div>
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>

      <button
        onClick={handleSubmit}
        disabled={loading || !file || !surgeonId}
        style={{
          ...buttonStyle,
          opacity: loading || !file || !surgeonId ? 0.6 : 1,
          cursor: loading || !file || !surgeonId ? "not-allowed" : "pointer",
        }}
      >
        {loading ? "Predicting…" : "Predict Phases"}
      </button>

      {error && <p style={errorStyle}>{error}</p>}
    </div>
  );
}

/* ── Styles ─────────────────────────────────────────────────────────────────── */

const cardStyle = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.2rem",
  boxShadow: "var(--shadow-soft)",
  display: "flex",
  flexDirection: "column",
  gap: "0.8rem",
};

const titleStyle = {
  margin: 0,
  fontWeight: 600,
  fontSize: "0.95rem",
  color: "var(--text-primary)",
};

const inputStyle = {
  display: "block",
  color: "var(--text-secondary)",
  fontSize: "0.85rem",
};

const dropdownWrapper = { display: "flex", flexDirection: "column", gap: "0.5rem" };
const dropdownLabel = { fontSize: "0.78rem", color: "var(--text-muted)" };

const selectWrapper = { position: "relative", display: "flex", alignItems: "center" };

const avatarDot = {
  position: "absolute",
  left: "0.5rem",
  width: 22,
  height: 22,
  borderRadius: "50%",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  fontSize: "0.6rem",
  fontWeight: 700,
  color: "#fff",
  pointerEvents: "none",
  zIndex: 1,
};

const selectStyle = {
  width: "100%",
  padding: "8px 0.8rem",
  borderRadius: "8px",
  border: "1px solid var(--border-subtle)",
  background: "#20232a",
  color: "var(--text-primary)",
  fontSize: "0.88rem",
  outline: "none",
  cursor: "pointer",
  appearance: "none",
};

const surgeonCard = {
  display: "flex",
  alignItems: "center",
  gap: "0.8rem",
  padding: "0.7rem 0.9rem",
  background: "var(--bg-main)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "10px",
};

const avatarLarge = {
  width: 38,
  height: 38,
  borderRadius: "50%",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  fontWeight: 700,
  fontSize: "0.85rem",
  color: "#fff",
  flexShrink: 0,
};

const surgeonCardInfo = { display: "flex", flexDirection: "column", gap: "0.15rem" };
const surgeonCardName = { fontWeight: 600, fontSize: "0.88rem", color: "var(--text-primary)" };
const surgeonCardTitle = { fontSize: "0.78rem", color: "var(--text-secondary)" };
const surgeonCardSpec = {
  fontSize: "0.72rem",
  color: "var(--accent)",
  background: "var(--accent)22",
  borderRadius: "999px",
  padding: "1px 7px",
  display: "inline-block",
  width: "fit-content",
};

const noProfilesMsg = {
  fontSize: "0.82rem",
  color: "var(--text-muted)",
  padding: "0.6rem 0",
};

const buttonStyle = {
  padding: "8px 14px",
  borderRadius: "8px",
  border: "1px solid var(--border-subtle)",
  background: "#20232a",
  color: "var(--text-primary)",
  fontSize: "0.85rem",
  fontWeight: 500,
};

const errorStyle = {
  margin: 0,
  fontSize: "0.8rem",
  color: "#f87171",
};
