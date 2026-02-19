// src/components/Header.jsx
export default function Header() {
  return (
    <header style={headerStyle}>
      <h1 style={titleStyle}>SICS Phase Recognition</h1>
      <p style={subtitleStyle}>
        AI-powered surgical phase understanding
      </p>
    </header>
  );
}

/* ===============================
   STYLES — CHATGPT DARK
   =============================== */

const headerStyle = {
  padding: "1.4rem 1.5rem",
  borderBottom: "1px solid var(--border-subtle)",
  background: "var(--bg-main)", // same as page background
};

const titleStyle = {
  margin: 0,
  fontSize: "1.25rem",
  fontWeight: 600,
  color: "var(--text-primary)",
};

const subtitleStyle = {
  marginTop: "0.3rem",
  fontSize: "0.85rem",
  color: "var(--text-muted)",
};
