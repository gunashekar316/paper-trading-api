import { useState } from "react";
import { Link } from "react-router-dom";
import { TrendingUp } from "lucide-react";

export default function AuthForm({
  title,
  subtitle,
  submitLabel,
  footerText,
  footerLinkLabel,
  footerTo,
  isSignup = false,
  onSubmit,
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await onSubmit(username.trim(), password);
    } catch (err) {
      setError(err.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand" style={{ padding: 0 }}>
          <span className="brand-badge">
            <TrendingUp size={17} />
          </span>
          <span>PaperDesk</span>
        </div>

        <div>
          <h1 style={{ margin: "0 0 4px", fontSize: "1.4rem" }}>{title}</h1>
          <p className="text-muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            {subtitle}
          </p>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="field">
            <span className="field-label">Username</span>
            <input
              className="input"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              minLength={3}
              maxLength={50}
              required
              autoComplete="username"
              placeholder="trader_alex"
            />
          </label>

          <label className="field">
            <span className="field-label">Password</span>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={isSignup ? 8 : 1}
              maxLength={128}
              required
              autoComplete={isSignup ? "new-password" : "current-password"}
              placeholder={isSignup ? "At least 8 characters" : "Your password"}
            />
          </label>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={submitting}
            style={{ marginTop: 4 }}
          >
            {submitting ? "Please wait..." : submitLabel}
          </button>
        </form>

        <p className="text-muted" style={{ margin: 0, fontSize: "0.88rem" }}>
          {footerText}{" "}
          <Link to={footerTo} style={{ color: "#93c5fd", fontWeight: 600 }}>
            {footerLinkLabel}
          </Link>
        </p>
      </div>
    </div>
  );
}