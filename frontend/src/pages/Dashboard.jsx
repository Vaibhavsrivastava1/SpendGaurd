
import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

import api from "../services/api";

const SEVERITY_COLORS = {
  HIGH: "#ef4444",
  MEDIUM: "#f59e0b",
  LOW: "#22c55e",
};

function MetricCard({ title, value, description }) {
  return (
    <div className="metric-card">
      <p>{title}</p>
      <h2>{value}</h2>
      <small>{description}</small>
    </div>
  );
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [distribution, setDistribution] = useState([]);
  const [recentFlags, setRecentFlags] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    try {
      setLoading(true);
      setError("");

      const [
        summaryResponse,
        departmentResponse,
        distributionResponse,
        recentFlagsResponse,
      ] = await Promise.all([
        api.get("/dashboard/summary"),
        api.get("/dashboard/department-spend"),
        api.get("/dashboard/flag-distribution"),
        api.get("/dashboard/recent-flags", {
          params: { limit: 10 },
        }),
      ]);

      setSummary(summaryResponse.data);
      setDepartments(departmentResponse.data);
      setDistribution(distributionResponse.data);
      setRecentFlags(recentFlagsResponse.data);
    } catch (err) {
      console.error("Dashboard loading failed:", err);
      setError(
        err.response?.data?.detail ||
        "Unable to load dashboard information."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) {
    return <div className="dashboard-message">Loading dashboard...</div>;
  }

  if (error) {
    return (
      <div className="dashboard-message error">
        <p>{error}</p>
        <button onClick={loadDashboard}>Retry</button>
      </div>
    );
  }

  if (!summary) {
    return <div className="dashboard-message">No dashboard data available.</div>;
  }

  const formatNumber = (value) =>
    Number(value || 0).toLocaleString("en-IN");

  const formatCurrency = (value) =>
    Number(value || 0).toLocaleString("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    });

  const chartData = distribution.map((item) => ({
    name: item.severity.toUpperCase(),
    value: item.count,
  }));

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <h1>Expense Overview</h1>
          <p>Monitor claims, spending and policy violations.</p>
        </div>

        <button onClick={loadDashboard}>Refresh</button>
      </header>

      <section className="metrics-grid">
        <MetricCard
          title="Total Claims"
          value={formatNumber(summary.total_claims)}
          description="Claims in the system"
        />

        <MetricCard
          title="Total Spend"
          value={formatCurrency(summary.total_spend_inr)}
          description="Total normalized expense"
        />

        <MetricCard
          title="Total Flags"
          value={formatNumber(summary.total_flags)}
          description="Detected flags"
        />

        <MetricCard
          title="Open Flags"
          value={formatNumber(summary.open_flags)}
          description="Awaiting review"
        />

        <MetricCard
          title="High Severity"
          value={formatNumber(summary.high_severity_flags)}
          description="High severity flags"
        />
      </section>

      <section className="dashboard-grid">
        <div className="dashboard-panel">
          <h2>Flag Distribution</h2>

          {chartData.length === 0 ? (
            <p>No flag distribution available.</p>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={chartData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={95}
                  label
                >
                  {chartData.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={SEVERITY_COLORS[entry.name] || "#64748b"}
                    />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="dashboard-panel">
          <h2>Department-wise Spend</h2>

          {departments.length === 0 ? (
            <p>No department spend data available.</p>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart
  data={departments}
  margin={{ top: 20, right: 25, left: 35, bottom: 10 }}
>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="department" />
                <YAxis
  width={90}
  tick={{ fontSize: 12 }}
  tickMargin={8}
/>
                <Tooltip
                  formatter={(value) => formatCurrency(value)}
                />
                <Legend />
                <Bar
                  dataKey="total_spend_inr"
                  name="Total Spend"
                  fill="#3b82f6"
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </section>

      <section className="dashboard-panel recent-flags">
        <h2>Recent Flags</h2>

        {recentFlags.length === 0 ? (
          <p>No flags found.</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Flag ID</th>
                  <th>Claim ID</th>
                  <th>Rule</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {recentFlags.map((flag) => (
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
                    <td>{flag.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}

