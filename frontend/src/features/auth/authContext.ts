import { createContext } from "react";
import type { RegisterInput, User } from "./types";

export type AuthStatus = "loading" | "authenticated" | "guest";

export interface AuthContextValue {
  status: AuthStatus;
  user: User | null;
  csrfToken: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => Promise<void>;
  /** Clear local authenticated state after the API reports 401. */
  signOutLocally: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
