import { useState, useRef } from "react";

const SUGGESTED_QUESTIONS = [
  "What are the key phases in SICS surgery?",
  "Which phases have the highest bleeding risk?",
  "What complications can occur during capsulorrhexis?",
  "When is the IOL lens inserted?",
];

export default function LLMAssistant({ predictions }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  const sendMessage = async (text = input) => {
    const userText = text.trim();
    if (!userText) return;

    // Guard: predictions required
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

      let reply = data.answer || "Unable to get response.";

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

  const clearChat = () => {
    setMessages([]);
    setInput("");
  };

  return (
    <div style={container}>
      <div style={headerRow}>
        <div style={header}>AI Assistant</div>
        {messages.length > 0 && (
          <button onClick={clearChat} style={clearButton}>
            Clear
          </button>
        )}
      </div>

      <div style={chatArea}>
        <div style={suggestedContainer}>
          <div style={suggestedTitle}>Suggested questions:</div>
          {SUGGESTED_QUESTIONS.map((q, i) => (
            <button
              key={i}
              onClick={() => sendMessage(q)}
              style={suggestedButton}
              disabled={loading}
            >
              {q}
            </button>
          ))}
        </div>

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
          <div style={aiBubble}>
            <span style={thinkingDots}>Thinking</span>
          </div>
        )}
        
        <div ref={chatEndRef} />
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
          onClick={() => sendMessage()}
          disabled={loading || !input.trim()}
          style={{
            ...sendButton,
            opacity: loading || !input.trim() ? 0.5 : 1,
            cursor: loading || !input.trim() ? "not-allowed" : "pointer",
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}

/* ===============================
   STYLES
   =============================== */

const container = {
  display: "flex",
  flexDirection: "column",
  height: "100%",
  minHeight: 0,
};

const headerRow = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
  paddingBottom: "0.6rem",
  borderBottom: "1px solid var(--border-subtle)",
  marginBottom: "0.6rem",
};

const header = {
  fontSize: "0.95rem",
  fontWeight: 600,
  color: "var(--text-primary)",
};

const clearButton = {
  padding: "4px 10px",
  fontSize: "0.75rem",
  borderRadius: "6px",
  border: "1px solid var(--border-subtle)",
  background: "transparent",
  color: "var(--text-muted)",
  cursor: "pointer",
};

const chatArea = {
  flex: 1,
  overflowY: "auto",
  display: "flex",
  flexDirection: "column",
  gap: "0.6rem",
  paddingRight: "4px",
  minHeight: 0,
};

const placeholder = {
  fontSize: "0.85rem",
  color: "var(--text-muted)",
  marginBottom: "1rem",
};

const suggestedContainer = {
  display: "flex",
  flexDirection: "column",
  gap: "0.5rem",
  marginBottom: "1rem",
};

const suggestedTitle = {
  fontSize: "0.8rem",
  color: "var(--text-muted)",
  marginBottom: "0.3rem",
};

const suggestedButton = {
  padding: "8px 12px",
  fontSize: "0.8rem",
  borderRadius: "8px",
  border: "1px solid var(--border-subtle)",
  background: "#1e2026",
  color: "var(--text-secondary)",
  cursor: "pointer",
  textAlign: "left",
  transition: "background 0.2s",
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

const thinkingDots = {
  animation: "blink 1.4s infinite",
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
