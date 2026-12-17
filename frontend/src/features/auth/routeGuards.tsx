import { Navigate, Outlet, useLocation } from "react-router-dom";
import { safeRedirectPath } from "./safeRedirect";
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

/**
 * Login and Register: signed-in users go to the page they were heading to, else the Dashboard.
 * This redirect also fires right after a successful sign-in, so it must honour the same
 * return path as the Login page does.
 */
export function GuestOnly() {
  const { status } = useAuth();
  const from = (useLocation().state as { from?: unknown } | null)?.from;
  if (status === "loading") return <LoadingScreen />;
  if (status === "authenticated") return <Navigate to={safeRedirectPath(from)} replace />;
  return <Outlet />;
}
