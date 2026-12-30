
import { useState } from "react";
import { Bot, Send, RefreshCw, FileText, User } from "lucide-react";
import api from "../services/api";

export default function PolicyAssistant() {
  const [question, setQuestion] = useState("");
  const [grade, setGrade] = useState("");
  const [cityTier, setCityTier] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function sendMessage(event) {
    event.preventDefault();

    const currentQuestion = question.trim();

    if (currentQuestion.length < 3 || loading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", content: currentQuestion },
    ]);

    setQuestion("");
    setError("");
    setLoading(true);

    try {
      const response = await api.post("/ai/policy-chat", {
        question: currentQuestion,
        grade: grade || null,
        city_tier: cityTier || null,
        top_k: 5,
      });

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: response.data.answer,
          citations: response.data.citations || [],
        },
      ]);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to get a response. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    setMessages([]);
    setError("");
  }

  return (
    <main className="dashboard policy-assistant">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">SPENDGUARD AI</p>
          <h1>Policy Assistant</h1>
          <p className="muted-text">
            Ask questions about company travel and expense policies.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={clearChat}
          disabled={loading || messages.length === 0}
        >
          Clear chat
        </button>
      </header>

      <section className="info-card policy-chat-card">
        <div className="policy-chat-heading">
          <div className="policy-bot-icon">
            <Bot size={22} />
          </div>

          <div>
            <strong>SpendGuard Policy Assistant</strong>
            <p className="muted-text">
              Answers are grounded in retrieved policy evidence.
            </p>
          </div>
        </div>

        <div className="policy-messages">
          {messages.length === 0 && (
            <div className="policy-welcome">
              <Bot size={36} />
              <h2>How can I help you?</h2>
              <p>
                Ask about reimbursement limits, eligible expenses,
                approval authority or travel policies.
              </p>

              <div className="policy-suggestions">
                <button
                  onClick={() =>
                    setQuestion(
                      "What is the hotel reimbursement limit for G3 in Tier 2?"
                    )
                  }
                >
                  Hotel reimbursement limit for G3
                </button>

                <button
                  onClick={() =>
                    setQuestion(
                      "What is the meal reimbursement limit for G3 in Tier 2?"
                    )
                  }
                >
                  Meal reimbursement limit for G3
                </button>

                <button
                  onClick={() =>
                    setQuestion(
                      "Who can approve an expense claim of 50000 INR?"
                    )
                  }
                >
                  Expense approval authority
                </button>
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <article
              className={`policy-message ${message.role}`}
              key={index}
            >
              <div className="policy-message-icon">
                {message.role === "user" ? (
                  <User size={18} />
                ) : (
                  <Bot size={18} />
                )}
              </div>

              <div className="policy-message-body">
                <strong>
                  {message.role === "user" ? "You" : "Policy Assistant"}
                </strong>

                <p>{message.content}</p>

                {message.citations?.length > 0 && (
                  <div className="policy-citations">
                    <strong>
                      <FileText size={15} /> Sources
                    </strong>

                    {message.citations.map((citation, citationIndex) => (
                      <div key={citationIndex}>
                        <span>{citation.document}</span>

                        {citation.section && (
                          <span> · {citation.section}</span>
                        )}

                        {citation.record_id && (
                          <span> · Record: {citation.record_id}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </article>
          ))}

          {loading && (
            <div className="policy-loading">
              <RefreshCw size={17} className="spin" />
              Searching policy documents...
            </div>
          )}
        </div>

        <div className="policy-context-selectors">
          <select
            value={grade}
            onChange={(event) => setGrade(event.target.value)}
            disabled={loading}
          >
            <option value="">Select Grade (optional)</option>
            {["G1", "G2", "G3", "G4", "G5"].map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>

          <select
            value={cityTier}
            onChange={(event) => setCityTier(event.target.value)}
            disabled={loading}
          >
            <option value="">Select City Tier (optional)</option>
            {["TIER_1", "TIER_2", "TIER_3"].map((item) => (
              <option key={item} value={item}>
                {item.replace("_", " ")}
              </option>
            ))}
          </select>
        </div>

        {error && <p className="error-message">{error}</p>}

        <form className="policy-chat-form" onSubmit={sendMessage}>
          <input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask something about company policies..."
            disabled={loading}
          />

          <button
            type="submit"
            className="primary-button"
            disabled={loading || question.trim().length < 3}
          >
            <Send size={17} />
            Send
          </button>
        </form>

        <p className="policy-disclaimer">
          Responses are based on available policy evidence. Verify important
          decisions against the official policy documents.
        </p>
      </section>
    </main>
  );
}
