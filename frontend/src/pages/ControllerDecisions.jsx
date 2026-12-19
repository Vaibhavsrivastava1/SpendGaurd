

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CheckCircle,
  XCircle,
  RefreshCw,
  ShieldCheck,
  MessageSquare
} from "lucide-react";
import api from "../services/api";

export default function ControllerDecisions() {
  const navigate = useNavigate();

  const [flags, setFlags] = useState([]);
  const [selectedFlag, setSelectedFlag] = useState(null);
  const [resolution, setResolution] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadFlags() {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/flags/", {
        params: { status: "OPEN", skip: 0, limit: 100 },
      });

      const data = Array.isArray(response.data) ? response.data : [];
      setFlags(data);

      if (selectedFlag) {
        const updated = data.find(
          (flag) => flag.flag_id === selectedFlag.flag_id
        );
        setSelectedFlag(updated || null);
        if (!updated) setResolution(null);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load flags.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadFlags();
  }, []);

  async function generateRecommendation() {
    if (!selectedFlag) return;

    try {
      setActionLoading(true);
      setError("");
      setMessage("");

      const response = await api.post(
        `/flags/${selectedFlag.flag_id}/recommend`,
        {
          recommended_action: "APPROVE",
          draft_reason:
            "Review the claim details and verify the applicable expense policy before making a final decision.",
        }
      );

      setResolution(response.data);
      setMessage("Recommendation generated successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to generate recommendation."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function submitDecision(decision) {
    if (!selectedFlag) return;

    if (!resolution || resolution.status !== "PENDING") {
      setError("Generate a pending recommendation before making a decision.");
      return;
    }

    const labels = {
      APPROVED: "approve",
      REJECTED: "reject",
      INFO_REQUESTED: "request more information for",
    };

    const confirmed = window.confirm(
      `Are you sure you want to ${labels[decision]} this flag?`
    );

    if (!confirmed) return;

    try {
      setActionLoading(true);
      setError("");
      setMessage("");

      const response = await api.post(
        `/flags/${selectedFlag.flag_id}/resolve`,
        { decision }
      );

      setResolution(response.data);
      setMessage(`Decision submitted: ${decision}.`);

      await loadFlags();
      setSelectedFlag(null);
      setResolution(null);
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to submit decision."
      );
    } finally {
      setActionLoading(false);
    }
  }

  return (
    <main className="dashboard controller-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">CONTROLLER WORKSPACE</p>
          <h1>Decision Review</h1>
          <p className="muted-text">
            Review flagged expenses and make final decisions.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={loadFlags}
          disabled={loading || actionLoading}
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </header>

      {error && <p className="error-message">{error}</p>}
      {message && <p className="success-message">{message}</p>}

      <div className="controller-layout">
        <section className="info-card decision-queue">
          <h2>Pending Flags ({flags.length})</h2>

          {loading ? (
            <p>Loading pending flags...</p>
          ) : flags.length === 0 ? (
            <p className="muted-text">No pending flags found.</p>
          ) : (
            <div className="decision-list">
              {flags.map((flag) => (
                <button
                  key={flag.flag_id}
                  className={`decision-list-item ${
                    selectedFlag?.flag_id === flag.flag_id ? "active" : ""
                  }`}
                  onClick={() => {
                    setSelectedFlag(flag);
                    setResolution(null);
                    setMessage("");
                    setError("");
                  }}
                >
                  <div className="decision-item-top">
                    <strong>Flag #{flag.flag_id}</strong>
                    <span className="severity-badge">{flag.severity}</span>
                  </div>

                  <span>Claim #{flag.claim_id}</span>
                  <span>{flag.rule_code}</span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="info-card decision-detail">
          {!selectedFlag ? (
            <div className="empty-selection">
              <ShieldCheck size={36} />
              <h2>Select a flag to review</h2>
              <p className="muted-text">
                Choose a pending flag from the queue to inspect its details.
              </p>
            </div>
          ) : (
            <>
              <div className="card-heading">
                <ShieldCheck size={20} />
                <h2>Flag #{selectedFlag.flag_id}</h2>
              </div>

              <div className="detail-grid">
                <div>
                  <span>Claim ID</span>
                  <strong>#{selectedFlag.claim_id}</strong>
                </div>
                <div>
                  <span>Rule</span>
                  <strong>{selectedFlag.rule_code}</strong>
                </div>
                <div>
                  <span>Severity</span>
                  <strong>{selectedFlag.severity}</strong>
                </div>
                <div>
                  <span>Risk Score</span>
                  <strong>{selectedFlag.score ?? "—"}</strong>
                </div>
                <div>
                  <span>Status</span>
                  <strong>{selectedFlag.status}</strong>
                </div>
              </div>

              <div className="reason-panel">
                <h3>Flag Explanation</h3>
                <p>
                  {selectedFlag.explanation || "No explanation available."}
                </p>
              </div>

              <button
                className="primary-button"
                disabled={actionLoading || Boolean(resolution)}
                onClick={generateRecommendation}
              >
                {actionLoading
                  ? "Processing..."
                  : resolution
                    ? "Recommendation Generated"
                    : "Generate Recommendation"}
              </button>

              {resolution && (
                <div className="recommendation-panel">
                  <h3>System Recommendation</h3>
                  <p>
                    <strong>Suggested action:</strong>{" "}
                    {resolution.recommended_action}
                  </p>
                  <p>
                    <strong>Reason:</strong> {resolution.draft_reason}
                  </p>
                  <p className="muted-text">
                    Recommendation #{resolution.resolution_id}
                  </p>
                </div>
              )}

              <div className="decision-actions">
                <h3>Controller's Decision</h3>

                <button
                  className="approve-button"
                  disabled={actionLoading || resolution?.status !== "PENDING"}
                  onClick={() => submitDecision("APPROVED")}
                >
                  <CheckCircle size={17} /> Approve
                </button>

                <button
                  className="reject-button"
                  disabled={actionLoading || resolution?.status !== "PENDING"}
                  onClick={() => submitDecision("REJECTED")}
                >
                  <XCircle size={17} /> Reject
                </button>

                <button
                  className="secondary-button"
                  disabled={actionLoading || resolution?.status !== "PENDING"}
                  onClick={() => submitDecision("INFO_REQUESTED")}
                >
                  <MessageSquare size={17} /> Request More Information
                </button>
              </div>

              <button
                className="secondary-button"
                onClick={() => navigate(`/claims/${selectedFlag.claim_id}`)}
              >
                View Full Claim
              </button>
            </>
          )}
        </section>
      </div>
    </main>
  );
}

