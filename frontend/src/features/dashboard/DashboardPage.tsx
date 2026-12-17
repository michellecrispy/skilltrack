import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiRequestError } from "../../app/api";
import { useAuth } from "../auth/useAuth";

/** Placeholder until the dashboard summaries are built in a later Phase 5 sub-phase. */
export function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleLogout() {
    setBusy(true);
    setError(null);
    try {
      await logout();
      navigate("/login", { replace: true });
    } catch (caught) {
      setBusy(false);
      setError(
        caught instanceof ApiRequestError && caught.status === 403
          ? "Sign-out was blocked by a security check. Reload the page and try again."
          : "Sign-out failed. Please try again.",
      );
    }
  }

  return (
    <main className="shell">
      <section className="card" aria-labelledby="dashboard-title">
        <p className="eyebrow">🌱 SkillTrack</p>
        <h1 id="dashboard-title">Welcome, {user?.name}</h1>
        <p>You are signed in as {user?.email}. Skill tracking and dashboard summaries are next.</p>
        {error && (
          <p className="notice error" role="alert">
            {error}
          </p>
        )}
        <button type="button" className="secondary" onClick={handleLogout} disabled={busy}>
          {busy ? "Signing out…" : "Sign out"}
        </button>
      </section>
    </main>
  );
}
