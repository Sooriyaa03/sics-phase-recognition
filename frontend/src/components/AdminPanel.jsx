import { useEffect, useState } from "react";

const API = "http://localhost:8000/admin";

const AVATAR_COLORS = [
  "#60a5fa", "#34d399", "#f472b6", "#facc15",
  "#a78bfa", "#fb923c", "#38bdf8", "#4ade80",
];

const EMPTY_FORM = {
  name: "", title: "", specialization: "", bio: "", avatar_color: "#60a5fa",
};

function getInitials(name) {
  return name.split(" ").map(w => w[0]).join("").toUpperCase().slice(0, 2);
}

export default function AdminPanel() {
  const [profiles, setProfiles] = useState([]);
  const [surgeries, setSurgeries] = useState([]);
  const [filterPerf, setFilterPerf] = useState("all");

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProfile, setEditingProfile] = useState(null); // null = create
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");

  // Surgery table state
  const [editingRow, setEditingRow] = useState(null);
  const [editSurgeonVal, setEditSurgeonVal] = useState("");

  const fetchAll = async () => {
    const [prof, surg] = await Promise.all([
      fetch(`${API}/surgeon-profiles`).then(r => r.json()),
      fetch(`${API}/surgeries`).then(r => r.json()),
    ]);
    setProfiles(Array.isArray(prof) ? prof : []);
    setSurgeries(Array.isArray(surg) ? surg : []);
  };

  useEffect(() => { fetchAll(); }, []);

  // ── Modal helpers ────────────────────────────────────────────────────────────

  const openCreate = () => {
    setEditingProfile(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (profile) => {
    setEditingProfile(profile);
    setForm({
      name: profile.name,
      title: profile.title || "",
      specialization: profile.specialization || "",
      bio: profile.bio || "",
      avatar_color: profile.avatar_color || "#60a5fa",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!form.name.trim()) { setFormError("Name is required"); return; }

    const url = editingProfile
      ? `${API}/surgeon-profiles/${editingProfile.id}`
      : `${API}/surgeon-profiles`;
    const method = editingProfile ? "PATCH" : "POST";

    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form),
    });

    if (!res.ok) {
      const err = await res.json();
      setFormError(err.detail || "Failed to save");
      return;
    }

    setModalOpen(false);
    fetchAll();
  };

  const handleDeleteProfile = async (profile) => {
    if (!confirm(`Delete profile for "${profile.name}"? Their surgery records will remain.`)) return;
    await fetch(`${API}/surgeon-profiles/${profile.id}`, { method: "DELETE" });
    fetchAll();
  };

  // ── Surgery actions ──────────────────────────────────────────────────────────

  const handleDeleteSurgery = async (video_name) => {
    if (!confirm(`Delete surgery "${video_name}"?`)) return;
    await fetch(`${API}/surgeries/${encodeURIComponent(video_name)}`, { method: "DELETE" });
    fetchAll();
  };

  const handleToggleValid = async (video_name, current) => {
    await fetch(`${API}/surgeries/${encodeURIComponent(video_name)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ valid: !current }),
    });
    fetchAll();
  };

  const handleEditSurgeonName = async (video_name) => {
    const name = editSurgeonVal.trim();
    if (!name) return;
    await fetch(`${API}/surgeries/${encodeURIComponent(video_name)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ surgeon: name }),
    });
    setEditingRow(null);
    fetchAll();
  };

  // ── Filtered profiles ────────────────────────────────────────────────────────

  const filtered = profiles.filter(p => {
    const eff = p.avg_efficiency || 0;
    if (filterPerf === "high") return eff >= 80;
    if (filterPerf === "mid") return eff >= 60 && eff < 80;
    if (filterPerf === "low") return eff < 60;
    return true;
  });

  return (
    <div style={container}>
      <h2 style={pageTitle}>Admin Panel</h2>

      {/* ═══════════════════════════════════════════════════════════════════════
          SECTION 1 — SURGEON PROFILES
      ═══════════════════════════════════════════════════════════════════════ */}
      <section style={section}>
        <div style={sectionHeader}>
          <div>
            <h3 style={sectionTitle}>Surgeon Profiles</h3>
            <p style={sectionDesc}>{profiles.length} registered surgeons</p>
          </div>
          <div style={headerRight}>
            <div style={filterRow}>
              {["all", "high", "mid", "low"].map(f => (
                <button
                  key={f}
                  style={filterPerf === f ? activeFilterBtn : filterBtn}
                  onClick={() => setFilterPerf(f)}
                >
                  {f === "all" ? "All" : f === "high" ? "High ≥80%" : f === "mid" ? "Mid 60–79%" : "Low <60%"}
                </button>
              ))}
            </div>
            <button style={primaryBtn} onClick={openCreate}>+ New Profile</button>
          </div>
        </div>

        {filtered.length === 0 ? (
          <div style={emptyState}>
            No surgeon profiles yet. Click "New Profile" to add one.
          </div>
        ) : (
          <div style={cardsGrid}>
            {filtered.map(p => (
              <div key={p.id} style={profileCard}>
                {/* Avatar */}
                <div style={{ ...avatar, background: p.avatar_color }}>
                  {getInitials(p.name)}
                </div>

                {/* Info */}
                <div style={profileInfo}>
                  <div style={profileName}>{p.name}</div>
                  {p.title && <div style={profileTitle}>{p.title}</div>}
                  {p.specialization && (
                    <div style={profileSpec}>{p.specialization}</div>
                  )}
                  {p.bio && <div style={profileBio}>{p.bio}</div>}
                </div>

                {/* Stats */}
                <div style={profileStats}>
                  <div style={statItem}>
                    <span style={statNum}>{p.surgery_count}</span>
                    <span style={statLbl}>surgeries</span>
                  </div>
                  <div style={statItem}>
                    <span style={{
                      ...statNum,
                      color: p.avg_efficiency == null ? "var(--text-muted)"
                        : p.avg_efficiency >= 80 ? "#4ade80"
                        : p.avg_efficiency >= 60 ? "#fbbf24"
                        : "#f87171"
                    }}>
                      {p.avg_efficiency != null ? `${p.avg_efficiency}%` : "—"}
                    </span>
                    <span style={statLbl}>avg eff.</span>
                  </div>
                </div>

                {/* Actions */}
                <div style={cardActions}>
                  <button style={editBtn} onClick={() => openEdit(p)}>Edit</button>
                  <button style={dangerBtn} onClick={() => handleDeleteProfile(p)}>Delete</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* ═══════════════════════════════════════════════════════════════════════
          SECTION 2 — SURGERY DATA MANAGEMENT
      ═══════════════════════════════════════════════════════════════════════ */}
      <section style={section}>
        <h3 style={sectionTitle}>Surgery Data Management</h3>
        <p style={sectionDesc}>{surgeries.length} surgeries in database</p>

        <table style={table}>
          <thead>
            <tr>
              {["Video", "Surgeon", "Efficiency", "Frames", "In Average", "Status", "Actions"].map(h => (
                <th key={h} style={th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {surgeries.length === 0 ? (
              <tr><td colSpan={7} style={emptyCell}>No surgeries recorded</td></tr>
            ) : surgeries.map(s => (
              <tr key={s.video_name} style={{ ...tr, opacity: s.valid === false ? 0.5 : 1 }}>
                <td style={td}>{s.video_name}</td>
                <td style={td}>
                  {editingRow === s.video_name ? (
                    <div style={inlineEdit}>
                      <input
                        style={inlineInput}
                        value={editSurgeonVal}
                        onChange={e => setEditSurgeonVal(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && handleEditSurgeonName(s.video_name)}
                        autoFocus
                      />
                      <button style={smallBtn} onClick={() => handleEditSurgeonName(s.video_name)}>✓</button>
                      <button style={smallBtn} onClick={() => setEditingRow(null)}>✕</button>
                    </div>
                  ) : (
                    <span style={editableText}
                      onClick={() => { setEditingRow(s.video_name); setEditSurgeonVal(s.surgeon); }}
                      title="Click to edit"
                    >
                      {s.surgeon} ✎
                    </span>
                  )}
                </td>
                <td style={td}>{s.efficiency_score != null ? `${s.efficiency_score}%` : "—"}</td>
                <td style={td}>{s.total_frames?.toLocaleString() ?? "—"}</td>
                <td style={td}>
                  <span style={{ ...badge, background: s.include_in_average ? "#1d4ed833" : "#37415133", color: s.include_in_average ? "#60a5fa" : "#9ca3af" }}>
                    {s.include_in_average ? "Yes" : "No"}
                  </span>
                </td>
                <td style={td}>
                  <button
                    style={{ ...badge, cursor: "pointer", border: "none", background: s.valid !== false ? "#16a34a33" : "#dc262633", color: s.valid !== false ? "#4ade80" : "#f87171" }}
                    onClick={() => handleToggleValid(s.video_name, s.valid !== false)}
                  >
                    {s.valid !== false ? "Valid" : "Invalid"}
                  </button>
                </td>
                <td style={td}>
                  <button style={dangerBtn} onClick={() => handleDeleteSurgery(s.video_name)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* ═══════════════════════════════════════════════════════════════════════
          MODAL — Create / Edit Profile
      ═══════════════════════════════════════════════════════════════════════ */}
      {modalOpen && (
        <div style={modalOverlay} onClick={e => e.target === e.currentTarget && setModalOpen(false)}>
          <div style={modalBox}>
            <h3 style={modalTitle}>{editingProfile ? "Edit Profile" : "New Surgeon Profile"}</h3>

            {/* Avatar preview */}
            <div style={modalAvatarRow}>
              <div style={{ ...avatar, background: form.avatar_color, width: 56, height: 56, fontSize: "1.2rem" }}>
                {form.name ? getInitials(form.name) : "?"}
              </div>
              <div style={colorPicker}>
                {AVATAR_COLORS.map(c => (
                  <button
                    key={c}
                    style={{
                      ...colorSwatch,
                      background: c,
                      outline: form.avatar_color === c ? `2px solid #fff` : "none",
                    }}
                    onClick={() => setForm(f => ({ ...f, avatar_color: c }))}
                  />
                ))}
              </div>
            </div>

            <label style={fieldLabel}>Full Name *</label>
            <input style={fieldInput} value={form.name}
              onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
              placeholder="Dr. Jane Smith" />

            <label style={fieldLabel}>Title</label>
            <input style={fieldInput} value={form.title}
              onChange={e => setForm(f => ({ ...f, title: e.target.value }))}
              placeholder="e.g. Senior Ophthalmologist" />

            <label style={fieldLabel}>Specialization</label>
            <input style={fieldInput} value={form.specialization}
              onChange={e => setForm(f => ({ ...f, specialization: e.target.value }))}
              placeholder="e.g. Cataract Surgery, SICS" />

            <label style={fieldLabel}>Bio</label>
            <textarea style={{ ...fieldInput, height: 72, resize: "vertical" }}
              value={form.bio}
              onChange={e => setForm(f => ({ ...f, bio: e.target.value }))}
              placeholder="Short bio or notes..." />

            {formError && <div style={formErrorMsg}>{formError}</div>}

            <div style={modalActions}>
              <button style={ghostBtn} onClick={() => setModalOpen(false)}>Cancel</button>
              <button style={primaryBtn} onClick={handleSave}>
                {editingProfile ? "Save Changes" : "Create Profile"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/* ── Styles ─────────────────────────────────────────────────────────────────── */

const container = { display: "flex", flexDirection: "column", gap: "2rem" };
const pageTitle = { fontSize: "1.2rem", fontWeight: 700, margin: 0 };

const section = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", padding: "1.4rem",
  display: "flex", flexDirection: "column", gap: "1.2rem",
};

const sectionHeader = {
  display: "flex", justifyContent: "space-between",
  alignItems: "flex-start", flexWrap: "wrap", gap: "0.8rem",
};
const headerRight = { display: "flex", alignItems: "center", gap: "0.8rem", flexWrap: "wrap" };
const sectionTitle = { fontSize: "1rem", fontWeight: 600, margin: 0 };
const sectionDesc = { fontSize: "0.82rem", color: "var(--text-muted)", margin: "0.2rem 0 0" };

const filterRow = { display: "flex", gap: "0.4rem", flexWrap: "wrap" };
const filterBtn = {
  padding: "4px 10px", fontSize: "0.78rem", borderRadius: "6px",
  border: "1px solid var(--border-subtle)", background: "transparent",
  cursor: "pointer", color: "var(--text-secondary)",
};
const activeFilterBtn = { ...filterBtn, background: "var(--accent)", color: "#fff", border: "none" };

const primaryBtn = {
  padding: "8px 16px", borderRadius: "8px", border: "none",
  background: "var(--accent)", color: "#fff", cursor: "pointer",
  fontWeight: 600, fontSize: "0.85rem", whiteSpace: "nowrap",
};
const ghostBtn = {
  padding: "8px 16px", borderRadius: "8px",
  border: "1px solid var(--border-subtle)", background: "transparent",
  color: "var(--text-secondary)", cursor: "pointer", fontSize: "0.85rem",
};
const editBtn = {
  padding: "4px 10px", borderRadius: "6px",
  border: "1px solid var(--border-subtle)", background: "transparent",
  color: "var(--text-secondary)", cursor: "pointer", fontSize: "0.78rem",
};
const dangerBtn = {
  padding: "4px 10px", borderRadius: "6px", border: "none",
  background: "#dc262622", color: "#f87171", cursor: "pointer",
  fontSize: "0.78rem", fontWeight: 500,
};
const smallBtn = {
  padding: "2px 8px", borderRadius: "4px", border: "1px solid var(--border-subtle)",
  background: "transparent", color: "var(--text-secondary)", cursor: "pointer", fontSize: "0.8rem",
};

const emptyState = {
  padding: "2rem", textAlign: "center",
  color: "var(--text-muted)", fontSize: "0.88rem",
};

// Profile cards
const cardsGrid = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
  gap: "1rem",
};
const profileCard = {
  background: "var(--bg-main)", border: "1px solid var(--border-subtle)",
  borderRadius: "12px", padding: "1.2rem",
  display: "flex", flexDirection: "column", gap: "0.8rem",
};
const avatar = {
  width: 48, height: 48, borderRadius: "50%",
  display: "flex", alignItems: "center", justifyContent: "center",
  fontWeight: 700, fontSize: "1rem", color: "#fff", flexShrink: 0,
};
const profileInfo = { display: "flex", flexDirection: "column", gap: "0.2rem" };
const profileName = { fontWeight: 600, fontSize: "0.95rem", color: "var(--text-primary)" };
const profileTitle = { fontSize: "0.82rem", color: "var(--text-secondary)" };
const profileSpec = {
  fontSize: "0.75rem", color: "var(--accent)",
  background: "var(--accent)22", borderRadius: "999px",
  padding: "2px 8px", display: "inline-block", width: "fit-content",
};
const profileBio = {
  fontSize: "0.78rem", color: "var(--text-muted)",
  lineHeight: 1.5, marginTop: "0.2rem",
};
const profileStats = { display: "flex", gap: "1.2rem" };
const statItem = { display: "flex", flexDirection: "column", alignItems: "center" };
const statNum = { fontWeight: 700, fontSize: "1.1rem", color: "var(--text-primary)" };
const statLbl = { fontSize: "0.72rem", color: "var(--text-muted)" };
const cardActions = { display: "flex", gap: "0.5rem", marginTop: "auto" };

// Surgery table
const table = { width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" };
const th = {
  textAlign: "left", padding: "8px 12px", fontSize: "0.75rem",
  color: "var(--text-muted)", borderBottom: "1px solid var(--border-subtle)",
  fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em",
};
const tr = { borderBottom: "1px solid var(--border-subtle)" };
const td = { padding: "10px 12px", color: "var(--text-secondary)", verticalAlign: "middle" };
const emptyCell = { padding: "1.5rem", textAlign: "center", color: "var(--text-muted)" };
const badge = {
  display: "inline-block", padding: "2px 8px", borderRadius: "999px",
  fontSize: "0.78rem", fontWeight: 600,
};
const inlineEdit = { display: "flex", gap: "4px", alignItems: "center" };
const inlineInput = {
  padding: "4px 8px", fontSize: "0.8rem", borderRadius: "6px",
  border: "1px solid var(--border-subtle)", background: "var(--bg-main)",
  color: "var(--text-primary)", outline: "none",
};
const editableText = {
  cursor: "pointer", color: "var(--text-secondary)",
  borderBottom: "1px dashed var(--border-subtle)",
};

// Modal
const modalOverlay = {
  position: "fixed", inset: 0, background: "#00000088",
  display: "flex", alignItems: "center", justifyContent: "center",
  zIndex: 1000,
};
const modalBox = {
  background: "var(--bg-panel)", border: "1px solid var(--border-subtle)",
  borderRadius: "14px", padding: "1.8rem",
  width: "100%", maxWidth: 460,
  display: "flex", flexDirection: "column", gap: "0.8rem",
  maxHeight: "90vh", overflowY: "auto",
};
const modalTitle = { fontSize: "1rem", fontWeight: 700, margin: 0 };
const modalAvatarRow = { display: "flex", alignItems: "center", gap: "1rem" };
const colorPicker = { display: "flex", gap: "6px", flexWrap: "wrap" };
const colorSwatch = {
  width: 22, height: 22, borderRadius: "50%",
  border: "none", cursor: "pointer", padding: 0,
};
const fieldLabel = { fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.2rem" };
const fieldInput = {
  width: "100%", padding: "8px 12px", borderRadius: "8px",
  border: "1px solid var(--border-subtle)", background: "var(--bg-main)",
  color: "var(--text-primary)", fontSize: "0.88rem", outline: "none",
  boxSizing: "border-box",
};
const formErrorMsg = { fontSize: "0.82rem", color: "#f87171" };
const modalActions = { display: "flex", justifyContent: "flex-end", gap: "0.6rem", marginTop: "0.4rem" };
