import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiRequestError, type FieldErrors } from "../../app/api";
import { AuthLayout } from "./AuthLayout";
import { FormField } from "../../components/FormField";
import { useAuth } from "./useAuth";

const PASSWORD_MIN = 8;
const PASSWORD_MAX = 128;
const NAME_MAX = 120;

/** Mirrors the backend rules so most mistakes are caught before a request is sent. */
function validate(name: string, email: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  const trimmedName = name.trim();
  if (!trimmedName) errors.name = ["Enter your name."];
  else if ([...trimmedName].length > NAME_MAX)
    errors.name = [`Use at most ${NAME_MAX} characters.`];
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()))
    errors.email = ["Enter a valid email address."];
  // Count Unicode characters (code points) like the backend; passwords are never trimmed.
  const length = [...password].length;
  if (length < PASSWORD_MIN || length > PASSWORD_MAX) {
    errors.password = [`Use ${PASSWORD_MIN} to ${PASSWORD_MAX} characters.`];
  }
  return errors;
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    const clientErrors = validate(name, email, password);
    setFieldErrors(clientErrors);
    setError(null);
    if (Object.keys(clientErrors).length) return;

    setSubmitting(true);
    try {
      await register({ name, email, password });
      navigate("/login", { replace: true, state: { registered: true, email: email.trim() } });
    } catch (caught) {
      setSubmitting(false);
      if (caught instanceof ApiRequestError && caught.status === 409) {
        setFieldErrors({ email: ["An account with this email already exists."] });
      } else if (caught instanceof ApiRequestError && caught.status === 422) {
        setFieldErrors(caught.fieldErrors);
        setError("Please correct the highlighted fields.");
      } else if (caught instanceof ApiRequestError && caught.status === 429) {
        setError("Too many registration attempts. Please wait and try again.");
      } else if (caught instanceof ApiRequestError && caught.status === 0) {
        setError(caught.message);
      } else {
        setError("Registration failed. Please try again.");
      }
    }
  }

  return (
    <AuthLayout title="Create your account">
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <form onSubmit={handleSubmit} noValidate>
        <FormField
          label="Name"
          autoComplete="name"
          required
          maxLength={NAME_MAX}
          value={name}
          errors={fieldErrors.name}
          onChange={(event) => setName(event.target.value)}
        />
        <FormField
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          errors={fieldErrors.email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <FormField
          label="Password"
          type="password"
          autoComplete="new-password"
          required
          hint={`${PASSWORD_MIN} to ${PASSWORD_MAX} characters.`}
          value={password}
          errors={fieldErrors.password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <button type="submit" className="primary" disabled={submitting}>
          {submitting ? "Creating account…" : "Create account"}
        </button>
      </form>
      <p className="switch">
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </AuthLayout>
  );
}
