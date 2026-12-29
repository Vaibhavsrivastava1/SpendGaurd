
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      await login(username, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.detail || "Login failed. Check your credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-container">
      <section className="login-brand-panel">
        <div className="login-brand">
          <div className="brand-icon">S</div>
          <span>SpendGuard</span>
        </div>

        <div className="brand-content">
          <span className="brand-tagline">SMARTER EXPENSE MANAGEMENT</span>
          <h1>
            Take control of
            <br />
            your expenses.
          </h1>
          <p>
            Intelligent expense monitoring, fraud detection, and
            transparent financial decisions — all in one place.
          </p>
        </div>

        <div className="brand-footer">
          Expense Intelligence Platform
        </div>
      </section>

      <section className="login-form-panel">
        <form onSubmit={handleSubmit} className="login-form">
          <div className="login-heading">
            <h2>Welcome back</h2>
            <p>Sign in to continue to your account.</p>
          </div>

          <div className="login-field">
            <label htmlFor="username">Username</label>
            <input
              id="username"
              type="text"
              placeholder="Enter your username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </div>

          <div className="login-field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>

          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}

          <button type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </button>

          <p className="login-security-note">
            Secure access to your expense management workspace.
          </p>
        </form>
      </section>
    </main>
  );
}
