import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "./useAuth";

function LoadingScreen() {
  return (
    <main className="shell">
      <p role="status" className="muted">
        Loading…
      </p>
    </main>
  );
}

/** Protected pages: guests go to Login, remembering where they were heading. */
export function RequireAuth() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "loading") return <LoadingScreen />;
  if (status === "guest") {
    const from = `${location.pathname}${location.search}`;
    return <Navigate to="/login" replace state={{ from }} />;
  }
  return <Outlet />;
}

/** Login and Register: signed-in users go to the Dashboard. */
export function GuestOnly() {
  const { status } = useAuth();
  if (status === "loading") return <LoadingScreen />;
  if (status === "authenticated") return <Navigate to="/dashboard" replace />;
  return <Outlet />;
}
