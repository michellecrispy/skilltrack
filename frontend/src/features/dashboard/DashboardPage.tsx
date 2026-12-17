import { Link } from "react-router-dom";
import { useAuth } from "../auth/useAuth";

/** Placeholder until the dashboard summaries are built in a later Phase 5 sub-phase. */
export function DashboardPage() {
  const { user } = useAuth();

  return (
    <section aria-labelledby="dashboard-title">
      <h1 id="dashboard-title">Welcome, {user?.name}</h1>
      <p>You are signed in as {user?.email}. Dashboard summaries are coming next.</p>
      <div className="actions start">
        <Link className="button secondary" to="/skills">
          View My Skills
        </Link>
        <Link className="button primary inline" to="/skills/new">
          + Add Skill
        </Link>
      </div>
    </section>
  );
}
