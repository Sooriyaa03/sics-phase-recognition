import { useState } from "react";

export default function LLMAssistant({ predictions }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendMessage = async () => {
    if (!input.trim()) return;

    // 🛡️ Guard: predictions required
    if (!predictions || predictions.length === 0) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "Please upload a video and run prediction first.",
        },
      ]);
      setInput("");
      return;
    }

    const userText = input.trim();
    setMessages((prev) => [...prev, { role: "user", text: userText }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("http://localhost:8000/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          predictions,
          question: userText,
        }),
      });

      if (!res.ok) throw new Error("Analyze request failed");

      const data = await res.json();

      let reply = "";

      // -------------------------
      // ANALYTIC RESPONSE
      // -------------------------
      if (data.type === "analytic") {
        reply = data.answer || "";

        if (data.phases && data.phases.length > 0) {
          reply += "\n\n";
          reply += data.phases
            .map(
              (p) =>
                `• ${p.name}: ${p.frames} frames (${p.percent}%)`
            )
            .join("\n");
        }
      }

      // -------------------------
      // INTERPRETIVE RESPONSE
      // -------------------------
      else if (data.type === "interpretive") {
        reply = data.answer || "";
      }

      // -------------------------
      // MIXED RESPONSE
      // -------------------------
      else if (data.type === "mixed") {
        reply =
          `Longest phase: ${data.analytics.longest_phase}\n` +
          `Duration: ${data.analytics.percent}%\n\n` +
          `Why:\n${data.explanation}`;
      }

      else {
        reply = "Unable to interpret the response.";
      }

      // -------------------------
      // ⚠ RISK FLAGS (NEW FEATURE)
      // -------------------------
      if (data.risks && data.risks.length > 0) {
        reply += "\n\n⚠ Possible workflow concerns:\n";
        reply += data.risks
          .map((r) => `• ${r.phase} (${r.percent}%)`)
          .join("\n");
      }

      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: reply },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text:
            "The assistant failed to respond. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={container}>
      <div style={header}>AI Assistant</div>

      <div style={chatArea}>
        {messages.length === 0 && (
          <div style={placeholder}>
            Ask about phase durations, workflow, or anomalies.
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            style={m.role === "user" ? userBubble : aiBubble}
          >
            {m.text}
          </div>
        ))}

        {loading && (
          <div style={aiBubble}>Thinking…</div>
        )}
      </div>

      <div style={inputArea}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the surgery…"
          style={textarea}
          rows={2}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              sendMessage();
            }
          }}
        />
        <button
          onClick={sendMessage}
          disabled={loading}
          style={sendButton}
        >
          Send
        </button>
      </div>
    </div>
  );
}

/* ===============================
   STYLES — CHATGPT DARK
   =============================== */

const container = {
  display: "flex",
  flexDirection: "column",
  height: "100%",
};

const header = {
  fontSize: "0.95rem",
  fontWeight: 600,
  paddingBottom: "0.6rem",
  borderBottom: "1px solid var(--border-subtle)",
  marginBottom: "0.6rem",
  color: "var(--text-primary)",
};

const chatArea = {
  flex: 1,
  overflowY: "auto",
  display: "flex",
  flexDirection: "column",
  gap: "0.6rem",
  paddingRight: "4px",
};

const placeholder = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
};

const userBubble = {
  alignSelf: "flex-end",
  background: "#2a2d34",
  color: "var(--text-primary)",
  padding: "8px 12px",
  borderRadius: "10px",
  fontSize: "0.85rem",
  maxWidth: "85%",
};

const aiBubble = {
  alignSelf: "flex-start",
  background: "#1e2026",
  color: "var(--text-primary)",
  padding: "8px 12px",
  borderRadius: "10px",
  fontSize: "0.85rem",
  maxWidth: "85%",
  whiteSpace: "pre-wrap",
};

const inputArea = {
  display: "flex",
  gap: "0.5rem",
  marginTop: "0.6rem",
};

const textarea = {
  flex: 1,
  resize: "none",
  background: "#1e2026",
  color: "var(--text-primary)",
  border: "1px solid var(--border-subtle)",
  borderRadius: "8px",
  padding: "8px",
  fontSize: "0.85rem",
};

const sendButton = {
  padding: "8px 12px",
  fontSize: "0.85rem",
  borderRadius: "8px",
  border: "1px solid var(--border-subtle)",
  background: "#20232a",
  color: "var(--text-primary)",
  cursor: "pointer",
};
