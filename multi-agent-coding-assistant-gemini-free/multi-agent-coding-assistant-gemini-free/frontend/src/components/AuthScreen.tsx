import { useState, type FormEvent } from "react";

interface AuthUser {
  id: string;
  name: string;
  email: string;
}

export interface AuthSession {
  user: AuthUser;
  token: string;
  expires_at?: string;
}

interface Props {
  onAuthenticated: (session: AuthSession) => void;
}

type AuthMode = "login" | "register";

export default function AuthScreen({ onAuthenticated }: Props) {
  const [mode, setMode] = useState<AuthMode>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const response = await fetch(`http://localhost:8000/auth/${mode === "login" ? "login" : "register"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, ...(mode === "register" ? { name } : {}) }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Authentication failed");
      }
      onAuthenticated(data as AuthSession);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Could not reach the authentication service");
    } finally {
      setIsSubmitting(false);
    }
  }

  function changeMode(nextMode: AuthMode) {
    setMode(nextMode);
    setError(null);
  }

  return (
    <main className="auth-screen">
      <section className="auth-layout" aria-label="Account access">
        <div className="auth-intro">
          <div className="brand-mark" aria-hidden="true">M</div>
          <p className="eyebrow">YOUR BUILD WORKSPACE</p>
          <h1>Good work starts with a clear brief.</h1>
          <p className="auth-description">Sign in to coordinate your agents, review generated files, and keep your projects together.</p>
          <div className="auth-points" aria-label="Workspace features">
            <span><i aria-hidden="true" /> One workspace for every build</span>
            <span><i aria-hidden="true" /> Project history tied to your account</span>
          </div>
        </div>

        <div className="auth-form-panel">
          <div className="auth-heading">
            <h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2>
            <p>{mode === "login" ? "Sign in to continue to your workspace." : "A few details and you’re ready to build."}</p>
          </div>
          <div className="auth-mode-switch" role="group" aria-label="Account action">
            <button type="button" aria-pressed={mode === "login"} onClick={() => changeMode("login")}>Sign in</button>
            <button type="button" aria-pressed={mode === "register"} onClick={() => changeMode("register")}>Create account</button>
          </div>
          <form className="auth-form" onSubmit={handleSubmit}>
            {mode === "register" && (
              <label>
                <span>Name</span>
                <input autoComplete="name" required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} />
              </label>
            )}
            <label>
              <span>Email</span>
              <input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
            </label>
            <label>
              <span>Password</span>
              <input type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={mode === "register" ? 8 : undefined} required value={password} onChange={(event) => setPassword(event.target.value)} />
              {mode === "register" && <small>Use at least 8 characters.</small>}
            </label>
            {error && <p className="auth-error" role="alert">{error}</p>}
            <button className="auth-submit" type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Please wait..." : mode === "login" ? "Sign in to workspace" : "Create account"}
            </button>
          </form>
          <p className="auth-footnote">Your account keeps your generated project history private.</p>
        </div>
      </section>
    </main>
  );
}