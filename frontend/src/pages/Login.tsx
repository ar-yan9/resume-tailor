import { useState } from "react";
import { api, ApiError } from "../api";
import type { User } from "../types";

interface Props {
  onSignedIn: (user: User) => void;
}

export default function Login({ onSignedIn }: Props) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Email and password are both needed.");
      return;
    }
    if (mode === "signup" && password.length < 8) {
      setError("Use at least 8 characters for the password.");
      return;
    }
    setBusy(true);
    try {
      const user = mode === "login" ? await api.login(email, password) : await api.signup(email, password, name);
      onSignedIn(user);
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Could not sign in");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth">
      <h1>{mode === "login" ? "Sign in" : "Create an account"}</h1>
      <p className="muted">
        Your resume details, jobs and saved versions stay with your account, so you pick up where you left
        off instead of starting again.
      </p>
      <form className="card stack" onSubmit={submit}>
        {mode === "signup" && (
          <label className="field">
            <span>Name</span>
            <input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" />
          </label>
        )}
        <label className="field">
          <span>Email</span>
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
          />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
          />
        </label>
        {error && (
          <div className="banner soft" role="alert">
            {error}
          </div>
        )}
        <button type="submit" disabled={busy}>
          {busy ? "Working..." : mode === "login" ? "Sign in" : "Create account"}
        </button>
        <button
          type="button"
          className="link"
          onClick={() => {
            setMode(mode === "login" ? "signup" : "login");
            setError("");
          }}
        >
          {mode === "login" ? "No account yet? Create one" : "Already have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}
