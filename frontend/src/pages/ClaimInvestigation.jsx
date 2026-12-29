
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  FileText,
  UserRound,
  AlertTriangle,
  RefreshCw,
  Bot,
  Sparkles,
  ShieldCheck,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

import api from "../services/api";

function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatCurrency(amount, currency) {
  const symbols = {
    INR: "₹",
    USD: "$",
    EUR: "€",
    GBP: "£",
  };

  return `${symbols[currency] || currency + " "}${Number(
    amount || 0
  ).toFixed(2)}`;
}

function StatusBadge({ status }) {
  const normalized = (status || "UNKNOWN").toUpperCase();

  return (
    <span className={`status-badge status-${normalized.toLowerCase()}`}>
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function SeverityBadge({ severity }) {
  const normalized = (severity || "UNKNOWN").toUpperCase();

  return (
    <span className={`severity-badge severity-${normalized.toLowerCase()}`}>
      {normalized}
    </span>
  );
}

export default function ClaimInvestigation() {
  const { claimId } = useParams();
  const navigate = useNavigate();

  const [claim, setClaim] = useState(null);
  const [flags, setFlags] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // AI investigation state
  const [aiReport, setAiReport] = useState("");
  const [aiToolResults, setAiToolResults] = useState([]);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [includeEmployeeHistory, setIncludeEmployeeHistory] =
    useState(false);
  const [showToolResults, setShowToolResults] = useState(false);

  async function loadClaim() {
    try {
      setLoading(true);
      setError("");

      const [claimResponse, flagsResponse] = await Promise.all([
        api.get(`/claims/${claimId}`),
        api.get("/flags/", {
          params: {
            claim_id: claimId,
            skip: 0,
            limit: 100,
          },
        }),
      ]);

      setClaim(claimResponse.data);

      setFlags(
        Array.isArray(flagsResponse.data)
          ? flagsResponse.data
          : []
      );
    } catch (err) {
      console.error("Claim investigation error:", err);

      setError(
        err.response?.data?.detail ||
          "Unable to load claim details."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadClaim();
  }, [claimId]);

  // --------------------------------------------------
  // RUN AI INVESTIGATION
  // --------------------------------------------------

  async function runAIInvestigation() {
    try {
      setAiLoading(true);
      setAiError("");
      setAiReport("");
      setAiToolResults([]);
      setShowToolResults(false);

      const response = await api.post(
        `/ai/investigate/${claimId}`,
        {
          instructions:
            "Investigate ONLY this expense claim. " +
            "Retrieve claim details, employee information, " +
            "associated flags and relevant expense policy evidence. " +
            "Convert expense amounts into INR where required. " +
            "Identify potential risks and explain the supporting evidence. " +
            "Do not invent information. " +
            "Do not automatically approve or reject the claim. " +
            "Provide investigation findings and recommended next steps.",

          include_employee_history: includeEmployeeHistory,
          allow_draft_resolution: false,
        }
      );

      if (!response.data?.success) {
        throw new Error("Investigation did not complete successfully.");
      }

      setAiReport(response.data.report || "");
      setAiToolResults(
        Array.isArray(response.data.tool_results)
          ? response.data.tool_results
          : []
      );
    } catch (err) {
      console.error("AI investigation error:", err);

      setAiError(
        err.response?.data?.detail ||
          err.message ||
          "AI investigation failed. Please try again."
      );
    } finally {
      setAiLoading(false);
    }
  }

  const totalAmount =
    claim?.lines?.reduce(
      (total, line) => total + Number(line.amount || 0),
      0
    ) || 0;

  if (loading) {
    return (
      <main className="dashboard">
        Loading claim investigation...
      </main>
    );
  }

  if (error) {
    return (
      <main className="dashboard">
        <button
          className="secondary-button"
          onClick={() => navigate(-1)}
        >
          <ArrowLeft size={16} /> Back
        </button>

        <p className="error-message">{error}</p>

        <button
          className="primary-button"
          onClick={loadClaim}
        >
          <RefreshCw size={16} /> Retry
        </button>
      </main>
    );
  }

  if (!claim) {
    return (
      <main className="dashboard">
        Claim not found.
      </main>
    );
  }

  const employee = claim.employee;

  return (
    <main className="dashboard claim-investigation">

      {/* HEADER */}

      <button
        className="back-button"
        onClick={() => navigate(-1)}
      >
        <ArrowLeft size={18} /> Back
      </button>

      <header className="page-header">
        <div>
          <p className="eyebrow">CLAIM INVESTIGATION</p>

          <h1>Claim #{claim.claim_id}</h1>

          <p className="muted-text">
            Review claim information, employee details and policy flags.
          </p>
        </div>

        <StatusBadge status={claim.status} />
      </header>

      {/* CLAIM AND EMPLOYEE INFORMATION */}

      <section className="investigation-grid">

        <article className="info-card">
          <div className="card-heading">
            <FileText size={19} />
            <h2>Claim Overview</h2>
          </div>

          <div className="detail-grid">
            <div>
              <span>Claim ID</span>
              <strong>#{claim.claim_id}</strong>
            </div>

            <div>
              <span>Employee ID</span>
              <strong>#{claim.employee_id}</strong>
            </div>

            <div>
              <span>Claim Date</span>
              <strong>{formatDate(claim.claim_date)}</strong>
            </div>

            <div>
              <span>Submission Date</span>
              <strong>{formatDate(claim.submission_date)}</strong>
            </div>
          </div>

          <div className="amount-summary">
            <span>Total Claim Amount</span>

            <strong>
              {formatCurrency(
                totalAmount,
                claim.lines?.[0]?.currency || "INR"
              )}
            </strong>

            <small>
              Sum of expense lines; original currencies are shown below.
            </small>
          </div>
        </article>

        <article className="info-card">
          <div className="card-heading">
            <UserRound size={19} />
            <h2>Employee Information</h2>
          </div>

          {employee ? (
            <div className="detail-grid">
              <div>
                <span>Name</span>
                <strong>{employee.name}</strong>
              </div>

              <div>
                <span>Employee ID</span>
                <strong>#{employee.employee_id}</strong>
              </div>

              <div>
                <span>Grade</span>
                <strong>{employee.grade}</strong>
              </div>

              <div>
                <span>Department</span>
                <strong>{employee.department}</strong>
              </div>

              <div>
                <span>City Tier</span>
                <strong>{employee.city_tier}</strong>
              </div>
            </div>
          ) : (
            <p className="muted-text">
              Employee details are not included in the claim API response yet.
            </p>
          )}
        </article>

      </section>

      {/* EXPENSE LINE ITEMS */}

      <section className="info-card">
        <div className="card-heading">
          <FileText size={19} />
          <h2>Expense Line Items</h2>

          <span className="count-badge">
            {claim.lines?.length || 0}
          </span>
        </div>

        {claim.lines?.length ? (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Merchant</th>
                  <th>Category</th>
                  <th>Amount</th>
                  <th>Currency</th>
                  <th>Receipt Hash</th>
                </tr>
              </thead>

              <tbody>
                {claim.lines.map((line) => (
                  <tr key={line.line_id}>
                    <td>{line.merchant}</td>
                    <td>{line.category}</td>

                    <td>
                      {formatCurrency(line.amount, line.currency)}
                    </td>

                    <td>{line.currency}</td>

                    <td
                      className="hash-cell"
                      title={line.receipt_hash}
                    >
                      {line.receipt_hash || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="muted-text">
            No expense line items found.
          </p>
        )}
      </section>

      {/* POLICY FLAGS */}

      <section className="info-card">
        <div className="card-heading">
          <AlertTriangle size={19} />
          <h2>Policy Flags</h2>

          <span className="count-badge">
            {flags.length}
          </span>
        </div>

        {flags.length ? (
          <div className="flags-list">
            {flags.map((flag) => (
              <article
                className="flag-item"
                key={flag.flag_id}
              >
                <div className="flag-topline">
                  <strong>{flag.rule_code}</strong>

                  <SeverityBadge severity={flag.severity} />
                </div>

                <p>
                  {flag.explanation || "No explanation available."}
                </p>

                <div className="flag-meta">
                  <span>Flag #{flag.flag_id}</span>
                  <span>Score: {flag.score ?? "—"}</span>

                  <StatusBadge status={flag.status} />
                </div>
              </article>
            ))}
          </div>
        ) : (
          <p className="muted-text">
            No policy flags are associated with this claim.
          </p>
        )}
      </section>

      {/* AI INVESTIGATION */}

      <section className="info-card ai-investigation-card">

        <div className="card-heading">
          <Bot size={21} />

          <h2>AI Audit Investigation</h2>

          <span className="count-badge">AI</span>
        </div>

        <p className="muted-text">
          Use the SpendGuard AI agent to analyze this claim using
          retrieved database records, expense policies and available evidence.
        </p>

        <label className="ai-option">
          <input
            type="checkbox"
            checked={includeEmployeeHistory}
            onChange={(event) =>
              setIncludeEmployeeHistory(event.target.checked)
            }
            disabled={aiLoading}
          />

          Include employee claim history in the investigation
        </label>

        <div className="ai-action-row">
          <button
            className="primary-button"
            onClick={runAIInvestigation}
            disabled={aiLoading}
          >
            {aiLoading ? (
              <>
                <RefreshCw size={17} className="spin" />
                Investigating...
              </>
            ) : (
              <>
                <Sparkles size={17} />
                Run AI Investigation
              </>
            )}
          </button>
        </div>

        {aiLoading && (
          <div className="ai-loading">
            <RefreshCw size={18} className="spin" />

            <p>
              The AI agent is retrieving claim information,
              checking relevant policies and analyzing evidence.
              This may take a little time.
            </p>
          </div>
        )}

        {aiError && (
          <div className="error-message">
            <strong>Investigation failed</strong>
            <p>{aiError}</p>
          </div>
        )}

        {aiReport && (
          <div className="ai-report-container">

            <div className="ai-report-heading">
              <div>
                <ShieldCheck size={20} />
                <h3>Investigation Report</h3>
              </div>

              <span className="status-badge status-completed">
                Completed
              </span>
            </div>

            <pre className="ai-report-content">
              {aiReport}
            </pre>

            <div className="ai-tool-section">

              <button
                className="secondary-button"
                onClick={() =>
                  setShowToolResults((previous) => !previous)
                }
              >
                <FileText size={17} />

                Evidence Sources ({aiToolResults.length})

                {showToolResults ? (
                  <ChevronUp size={17} />
                ) : (
                  <ChevronDown size={17} />
                )}
              </button>

              {showToolResults && (
                <div className="ai-tool-results">

                  {aiToolResults.length ? (
                    aiToolResults.map((item, index) => (
                      <article
                        className="ai-tool-item"
                        key={`${item.tool_name}-${index}`}
                      >
                        <div className="flag-topline">
                          <strong>{item.tool_name}</strong>

                          <StatusBadge
                            status={
                              item.success ? "SUCCESS" : "FAILED"
                            }
                          />
                        </div>

                        {item.success ? (
                          <pre>
                            {JSON.stringify(
                              item.result,
                              null,
                              2
                            )}
                          </pre>
                        ) : (
                          <p className="error-message">
                            {item.result?.error ||
                              "Tool execution failed."}
                          </p>
                        )}
                      </article>
                    ))
                  ) : (
                    <p className="muted-text">
                      No evidence tools were executed.
                    </p>
                  )}

                </div>
              )}
            </div>

            <p className="muted-text ai-disclaimer">
              AI findings are investigative assistance, not a final
              approval or rejection. The authorized human controller
              remains responsible for the decision.
            </p>

          </div>
        )}

      </section>

    </main>
  );
}
