import { useState } from "react";
import { predictPhases } from "../api";

export default function FileUpload({ onResult }) {
  const [file, setFile] = useState(null);
  const [doctor, setDoctor] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    if (!file) return;
    if (!doctor.trim()) {
      setError("Please enter doctor name");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await predictPhases(file, doctor);
      onResult(result, file);
      setDoctor("");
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

      {/* 👨‍⚕️ Doctor Name Input */}
      <input
        type="text"
        placeholder="Doctor / Surgeon Name"
        value={doctor}
        onChange={(e) => setDoctor(e.target.value)}
        style={textInputStyle}
      />

      <button
        onClick={handleSubmit}
        disabled={loading || !file}
        style={{
          ...buttonStyle,
          opacity: loading || !file ? 0.6 : 1,
          cursor: loading || !file ? "not-allowed" : "pointer",
        }}
      >
        {loading ? "Predicting…" : "Predict Phases"}
      </button>

      {error && <p style={errorStyle}>{error}</p>}
    </div>
  );
}

/* =============================== */

const cardStyle = {
  background: "var(--bg-panel)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "12px",
  padding: "1.2rem",
  boxShadow: "var(--shadow-soft)",
};

const titleStyle = {
  marginBottom: "0.8rem",
  fontWeight: 600,
  fontSize: "0.95rem",
  color: "var(--text-primary)",
};

const inputStyle = {
  display: "block",
  marginBottom: "0.6rem",
  color: "var(--text-secondary)",
};

const textInputStyle = {
  display: "block",
  width: "100%",
  marginBottom: "0.9rem",
  padding: "6px 8px",
  borderRadius: "6px",
  border: "1px solid var(--border-subtle)",
  background: "#20232a",
  color: "var(--text-primary)",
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
  marginTop: "0.7rem",
  fontSize: "0.8rem",
  color: "#f87171",
};