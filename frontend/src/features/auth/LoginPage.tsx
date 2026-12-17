import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiRequestError } from "../../app/api";
import { AuthLayout } from "./AuthLayout";
import { FormField } from "../../components/FormField";
import { safeRedirectPath } from "./safeRedirect";
import { useAuth } from "./useAuth";

interface LoginLocationState {
  from?: string;
  registered?: boolean;
  email?: string;
}

function loginErrorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    if (error.status === 401) return "Email or password is incorrect.";
    if (error.status === 429) return "Too many sign-in attempts. Please wait and try again.";
    if (error.status === 0) return error.message;
  }
  return "Sign-in failed. Please try again.";
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const state = (useLocation().state ?? {}) as LoginLocationState;
  const [email, setEmail] = useState(state.email ?? "");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await login(email, password);
      navigate(safeRedirectPath(state.from), { replace: true });
    } catch (caught) {
      setError(loginErrorMessage(caught));
      setPassword("");
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout title="Sign in">
      {state.registered && !error && (
        <p className="notice success" role="status">
          Account created. Sign in to continue.
        </p>
      )}
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <form onSubmit={handleSubmit} noValidate>
        <FormField
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <FormField
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <button type="submit" className="primary" disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>
      <p className="switch">
        New to SkillTrack? <Link to="/register">Create an account</Link>
      </p>
    </AuthLayout>
  );
}
