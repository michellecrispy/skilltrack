import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { ApiRequestError, apiRequest } from "../../app/api";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./authContext";
import type { AuthSession, RegisterInput, User } from "./types";

interface State {
  status: AuthStatus;
  user: User | null;
  // Kept in memory only (never localStorage); /auth/me returns it again after a reload.
  csrfToken: string | null;
}

const GUEST: State = { status: "guest", user: null, csrfToken: null };

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>({ status: "loading", user: null, csrfToken: null });

  useEffect(() => {
    let active = true;
    apiRequest<AuthSession>("/auth/me")
      .then((session) => {
        if (active) {
          setState({ status: "authenticated", user: session.user, csrfToken: session.csrf_token });
        }
      })
      .catch(() => {
        if (active) setState(GUEST);
      });
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const session = await apiRequest<AuthSession>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setState({ status: "authenticated", user: session.user, csrfToken: session.csrf_token });
  }, []);

  const register = useCallback(async (input: RegisterInput) => {
    // Registration never signs the user in; the Register page sends them to Login.
    await apiRequest<User>("/auth/register", { method: "POST", body: input });
  }, []);

  const signOutLocally = useCallback(() => setState(GUEST), []);

  const logout = useCallback(async () => {
    try {
      await apiRequest<void>("/auth/logout", { method: "POST", csrfToken: state.csrfToken });
    } catch (error) {
      // 401 means the session was already gone: the user is signed out either way.
      if (!(error instanceof ApiRequestError && error.status === 401)) throw error;
    }
    setState(GUEST);
  }, [state.csrfToken]);

  const value = useMemo<AuthContextValue>(
    () => ({ ...state, login, register, logout, signOutLocally }),
    [state, login, register, logout, signOutLocally],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
