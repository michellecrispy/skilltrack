import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { ApiRequestError } from "./api";
import { useAuth } from "../features/auth/useAuth";

/** Authenticated layout: a sidebar on desktop, a menu button and panel below 1024 px. */
export function AppShell() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [menuPath, setMenuPath] = useState(location.pathname);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const menuButton = useRef<HTMLButtonElement>(null);

  // Navigating closes the mobile menu.
  if (menuPath !== location.pathname) {
    setMenuPath(location.pathname);
    setMenuOpen(false);
  }

  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        menuButton.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    document.querySelector<HTMLElement>("#app-nav a")?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [menuOpen]);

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
    <div className="app">
      <header className="app-bar">
        <span className="brand">🌱 SkillTrack</span>
        <button
          ref={menuButton}
          type="button"
          className="menu-button"
          aria-expanded={menuOpen}
          aria-controls="app-nav"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? "Close menu" : "Menu"}
        </button>
      </header>
      <nav id="app-nav" className={menuOpen ? "sidebar open" : "sidebar"} aria-label="Main">
        <span className="brand sidebar-brand">🌱 SkillTrack</span>
        <ul>
          <li>
            <NavLink to="/dashboard">Dashboard</NavLink>
          </li>
          <li>
            <NavLink to="/skills" end={false}>
              My Skills
            </NavLink>
          </li>
        </ul>
        <div className="sidebar-footer">
          {error && (
            <p className="notice error" role="alert">
              {error}
            </p>
          )}
          <button type="button" className="secondary" onClick={handleLogout} disabled={busy}>
            {busy ? "Signing out…" : "Sign out"}
          </button>
        </div>
      </nav>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
