
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

const PAGE_SIZE = 15;

export default function FlagQueue() {
  const navigate = useNavigate();

  const [flags, setFlags] = useState([]);

  // Search and filters
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [severity, setSeverity] = useState("ALL");
  const [status, setStatus] = useState("ALL");
  const [sortBy, setSortBy] = useState("newest");

  // Pagination
  const [page, setPage] = useState(1);
  const [totalFlags, setTotalFlags] = useState(0);

  // Request state
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  // Debounce search input
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 400);

    return () => clearTimeout(timer);
  }, [search]);

  // Reset pagination when other filters change
  useEffect(() => {
    setPage(1);
  }, [severity, status, sortBy]);

  // Fetch flags from backend
  useEffect(() => {
    let cancelled = false;

    async function loadFlags() {
      try {
        setLoading(true);
        setError("");

        const params = {
          skip: (page - 1) * PAGE_SIZE,
          limit: PAGE_SIZE,
          search: debouncedSearch.trim() || undefined,
          severity: severity !== "ALL" ? severity : undefined,
          status: status !== "ALL" ? status : undefined,
          sort_by: sortBy,
        };

        const countParams = {
          search: params.search,
          severity: params.severity,
          status: params.status,
        };

        const [flagsResponse, countResponse] = await Promise.all([
          api.get("/flags/", { params }),
          api.get("/flags/count", { params: countParams }),
        ]);

        if (cancelled) return;

        setFlags(
          Array.isArray(flagsResponse.data)
            ? flagsResponse.data
            : []
        );

        setTotalFlags(
          Number(countResponse.data.total) || 0
        );
      } catch (err) {
        if (cancelled) return;

        console.error("Flag queue error:", err);

        setError(
          err.response?.data?.detail ||
          "Unable to load flags."
        );
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadFlags();

    return () => {
      cancelled = true;
    };
  }, [
    page,
    debouncedSearch,
    severity,
    status,
    sortBy,
    refreshKey,
  ]);

  const totalPages = Math.max(
    1,
    Math.ceil(totalFlags / PAGE_SIZE)
  );

  // Refresh current results
  function refreshFlags() {
    setRefreshKey((current) => current + 1);
  }

  // Clear all filters
  function resetFilters() {
    setSearch("");
    setDebouncedSearch("");
    setSeverity("ALL");
    setStatus("ALL");
    setSortBy("newest");
    setPage(1);
  }

  return (
    <main className="dashboard">

      {/* Header */}
      <header className="dashboard-header">
        <div>
          <h1>Flag Queue</h1>
          <p>
            Review and investigate suspicious expense claims.
          </p>
        </div>

        <button onClick={refreshFlags}>
          Refresh
        </button>
      </header>

      {/* Metrics */}
      <section className="metrics-grid">

        <div className="metric-card">
          <p>Flags on This Page</p>
          <h2>{flags.length.toLocaleString("en-IN")}</h2>
        </div>

        <div className="metric-card">
          <p>Matching Flags</p>
          <h2>{totalFlags.toLocaleString("en-IN")}</h2>
        </div>

        <div className="metric-card">
          <p>Open Flags on This Page</p>
          <h2>
            {flags.filter(
              (flag) =>
                String(flag.status).toUpperCase() === "OPEN"
            ).length.toLocaleString("en-IN")}
          </h2>
        </div>

      </section>

      {/* Search and Filters */}
      <section className="dashboard-panel">

        <h2>Search and Filters</h2>

        <div className="flag-filters">

          <input
            type="search"
            placeholder="Search flag ID, claim ID, rule..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="ALL">All severities</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
          </select>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="ALL">All statuses</option>
            <option value="OPEN">Open</option>
            <option value="REVIEWED">Reviewed</option>
            <option value="RESOLVED">Resolved</option>
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
          >
            <option value="newest">Newest first</option>
            <option value="score">Highest score</option>
          </select>

          <button onClick={resetFilters}>
            Clear filters
          </button>

        </div>

        {/* Result information */}
        <div className="filter-count">
          <span>
            Showing {flags.length} of{" "}
            {totalFlags.toLocaleString("en-IN")} matching flags
          </span>

          {loading && (
            <span> Updating results...</span>
          )}
        </div>

        {/* Error message */}
        {error && (
          <div className="dashboard-message error">
            <p>{error}</p>
            <button onClick={refreshFlags}>
              Retry
            </button>
          </div>
        )}

        {/* Flags table */}
        {!error && (
          flags.length === 0 ? (
            <p>
              {loading
                ? "Loading flags..."
                : "No flags match your filters."}
            </p>
          ) : (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Flag ID</th>
                    <th>Claim ID</th>
                    <th>Rule</th>
                    <th>Severity</th>
                    <th>Score</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {flags.map((flag) => (
                    <tr key={flag.flag_id}>
                      <td>{flag.flag_id}</td>
                      <td>{flag.claim_id}</td>
                      <td>{flag.rule_code}</td>

                      <td>
                        <span
                          className={`severity-badge ${String(
                            flag.severity
                          ).toLowerCase()}`}
                        >
                          {flag.severity}
                        </span>
                      </td>

                      <td>
                        {Number(flag.score).toFixed(2)}
                      </td>

                      <td>{flag.status}</td>

                      <td>
                        <button
                          onClick={() =>
                            navigate(`/claims/${flag.claim_id}`)
                          }
                        >
                          Investigate
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        )}

        {/* Pagination */}
        <div className="pagination">

          <button
            disabled={page <= 1 || loading}
            onClick={() => setPage((current) => current - 1)}
          >
            Previous
          </button>

          <span>
            Page {page} of {totalPages} (
            {totalFlags.toLocaleString("en-IN")} total)
          </span>

          <button
            disabled={page >= totalPages || loading}
            onClick={() => setPage((current) => current + 1)}
          >
            Next
          </button>

        </div>

      </section>
    </main>
  );
}


