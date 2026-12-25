"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { ArrowRight, BookOpen, Check, Eye, EyeOff, LockKeyhole, Mail, ShieldCheck, Sparkles, User } from "lucide-react";
import { Logo } from "@/components/ui/logo";
import { useDemo } from "@/components/providers/demo-provider";
import type { Role } from "@/lib/types";
import { workspaces } from "@/lib/demo-data";
import { forgotPassword, login, me, register, verifyEmail, resetPassword, oauthStart } from "@/lib/api/auth";
import { ApiErrorClass } from "@/lib/api/client";

const ACTIVE_CONTEXT_KEY = "aula-demo-v1-active";

function mapRole(memberships: Array<{ workspaceId: string; role: string }>): { role: Role; workspaceId: string } {
  const preferred = memberships?.[0];
  const ws = preferred?.workspaceId || workspaces[0].id;
  const r = (preferred?.role || "student").toLowerCase();
  if (r === "owner" || r === "admin") return { role: "admin", workspaceId: ws };
  if (r === "instructor" || r === "ta") return { role: "faculty", workspaceId: ws };
  return { role: "student", workspaceId: ws };
}

export default function LoginPage() {
  const router = useRouter();
  const { setRole, setWorkspaceId, notify } = useDemo();
  const [mode, setMode] = useState<"login" | "register" | "forgot" | "reset">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("instructor@example.com");
  const [password, setPassword] = useState("Pass123!word");
  const [confirmToken, setConfirmToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  function persistActiveContext(role: Role, workspaceId: string) {
    try {
      window.localStorage.setItem(ACTIVE_CONTEXT_KEY, JSON.stringify({ role, workspaceId }));
    } catch {
      // ignore
    }
  }

  async function finishAuth(role: Role, workspaceId: string, message: string) {
    setRole(role);
    setWorkspaceId(workspaceId);
    persistActiveContext(role, workspaceId);
    notify("Welcome to Aula", message, "info");
    router.push("/");
  }

  async function handleDemo() {
    setLoading(true);
    setError(null);
    try {
      // Fallback: local demo mode when API not reachable or not configured.
      const fallback = { role: "student" as Role, workspaceId: workspaces[0].id };
      await finishAuth(fallback.role, fallback.workspaceId, "You're previewing the local demo.");
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Sign-in failed.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setLoading(true);
    try {
      if (mode === "forgot") {
        await forgotPassword(email);
        setNotice("If the account exists, a reset link was sent to your inbox.");
        return;
      }
      if (mode === "reset") {
        await resetPassword(confirmToken, newPassword);
        setNotice("Password reset. You can now sign in with your new password.");
        setMode("login");
        return;
      }
      if (mode === "register") {
        if (!name.trim()) throw new Error("Full name is required.");
        await register({ email, password, full_name: name.trim() });
        setNotice("Account created. Check your email to verify your address, then sign in.");
        setMode("login");
        return;
      }

      // login
      await login({ email, password });
      try {
        const profile = await me();
        // Demo sign-in does not return workspace memberships; fall back to seeded defaults.
        const mapped = mapRole(profile.user.email ? [{ workspaceId: workspaces[0].id, role: "student" }] : [{ workspaceId: workspaces[0].id, role: "student" }]);
        await finishAuth(mapped.role, mapped.workspaceId, `Signed in as ${profile.user.full_name || profile.user.email}.`);
        return;
      } catch (e) {
        // me() may fail in pure demo mode; fall back to seeded demo account.
        const demoEmails: Record<string, { role: Role; workspaceId: string; name: string }> = {
          "dev.m@student.northstar.edu": { role: "student", workspaceId: workspaces[0].id, name: "student" },
          "maya@northstar.edu": { role: "faculty", workspaceId: workspaces[1].id, name: "faculty" },
          "leena@northstar.edu": { role: "admin", workspaceId: workspaces[1].id, name: "admin" },
        };
        const demo = demoEmails[email.toLowerCase()];
        if (demo) {
          await finishAuth(demo.role, demo.workspaceId, `You’re previewing the ${demo.name} experience.`);
          return;
        }
        throw e;
      }
    } catch (e) {
      const msg = e instanceof ApiErrorClass ? e.message : e instanceof Error ? e.message : "Sign-in failed.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleGoogle() {
    setError(null);
    try {
      const res = await oauthStart("google");
      if (res.authorization_url) {
        window.location.href = res.authorization_url;
      }
    } catch (e) {
      const msg = e instanceof ApiErrorClass ? e.message : "Google sign-in is not available.";
      notify("Google sign-in unavailable", msg, "info");
    }
  }

  return (
    <main className="login-page">
      <section className="login-showcase">
        <div className="login-showcase-top">
          <Logo light />
          <span>
            <ShieldCheck size={15} />
            Secure workspace
          </span>
        </div>
        <div className="login-showcase-copy">
          <p className="eyebrow">One place for every learning moment</p>
          <h1>
            Make space for
            <br />
            <em>meaningful learning.</em>
          </h1>
          <p>Courses, conversations, assessments, and progress—thoughtfully connected for learners and educators.</p>
          <div className="login-benefits">
            <span>
              <Check size={15} />
              Learn at your own rhythm
            </span>
            <span>
              <Check size={15} />
              Give feedback that moves people forward
            </span>
            <span>
              <Check size={15} />
              Keep every workspace private and organized
            </span>
          </div>
        </div>
        <div className="login-preview-card">
          <div className="login-preview-image">
            <Image src="/images/course-design.jpg" alt="" fill sizes="220px" loading="eager" fetchPriority="high" />
          </div>
          <div>
            <span>CONTINUE LEARNING</span>
            <strong>Human–Computer Interaction</strong>
            <p>Module 2 · From insights to design principles</p>
            <div>
              <i>
                <b />
              </i>
              <span>68%</span>
            </div>
          </div>
          <BookOpen size={20} />
        </div>
        <footer>
          <span>Trusted by learning teams at</span>
          <div>
            <strong>NORTHSTAR</strong>
            <strong>fieldwork.</strong>
            <strong>MERIDIAN</strong>
          </div>
        </footer>
        <span className="login-decoration login-decoration-one" />
        <span className="login-decoration login-decoration-two" />
      </section>

      <section className="login-form-side">
        <div className="login-mobile-logo">
          <Logo />
        </div>
        <div className="login-form-container">
          <div className="login-heading">
            <span className="login-spark">
              <Sparkles size={20} />
            </span>
            <h2>
              {mode === "register"
                ? "Create your account"
                : mode === "forgot"
                  ? "Reset your password"
                  : mode === "reset"
                    ? "Set a new password"
                    : "Welcome back"}
            </h2>
            <p>
              {mode === "register"
                ? "Create an account to join your Aula workspace."
                : mode === "forgot"
                  ? "Enter your email and we’ll send a reset link."
                  : mode === "reset"
                    ? "Enter your verification token and choose a new password."
                    : "Sign in to your Aula workspace to continue."}
            </p>
          </div>

          {error ? <p className="login-error" role="alert" style={{ color: "#b42318", marginBottom: 12 }}>{error}</p> : null}
          {notice ? <p className="login-notice" style={{ color: "#0f766e", marginBottom: 12 }}>{notice}</p> : null}

          <form onSubmit={handleSubmit} className="login-form">
            {mode === "register" ? (
              <label className="field">
                <span>Full name</span>
                <div className="input-with-icon">
                  <User size={17} />
                  <input type="text" required value={name} onChange={(event) => setName(event.target.value)} placeholder="Your name" />
                </div>
              </label>
            ) : null}

            {mode !== "reset" ? (
              <label className="field">
                <span>Email address</span>
                <div className="input-with-icon">
                  <Mail size={17} />
                  <input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
                </div>
              </label>
            ) : null}

            {mode === "reset" ? (
              <>
                <label className="field">
                  <span>Verification token</span>
                  <div className="input-with-icon">
                    <input type="text" required value={confirmToken} onChange={(event) => setConfirmToken(event.target.value)} placeholder="Token from your email" />
                  </div>
                </label>
                <label className="field">
                  <span>New password</span>
                  <div className="input-with-icon password-input">
                    <LockKeyhole size={17} />
                    <input type={showPassword ? "text" : "password"} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} />
                    <button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"}>
                      {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                    </button>
                  </div>
                </label>
              </>
            ) : (
              <label className="field">
                <span>Password</span>
                <div className="input-with-icon password-input">
                  <LockKeyhole size={17} />
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                  <button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"}>
                    {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </div>
              </label>
            )}

            {mode === "login" ? (
              <div className="login-form-options">
                <label>
                  <input type="checkbox" defaultChecked />
                  Keep me signed in
                </label>
                <button type="button" onClick={() => { setMode("forgot"); setError(null); setNotice(null); }}>
                  Forgot password?
                </button>
              </div>
            ) : null}

            <button className="button button-primary button-lg button-full" type="submit" disabled={loading}>
              {loading
                ? "Please wait…"
                : mode === "register"
                  ? "Create account"
                  : mode === "forgot"
                    ? "Send reset link"
                    : mode === "reset"
                      ? "Reset password"
                      : "Enter Aula"}
              <ArrowRight size={17} />
            </button>
          </form>

          {mode !== "login" ? (
            <p className="login-signup" style={{ marginTop: 12 }}>
              <button type="button" onClick={() => { setMode("login"); setError(null); setNotice(null); }}>
                Back to sign in
              </button>
            </p>
          ) : null}

          <div className="login-divider">
            <span>or</span>
          </div>
          <button className="button button-secondary button-full google-button" type="button" onClick={handleGoogle}>
            <span className="google-g">G</span>
            Continue with Google
          </button>

          <button className="button button-secondary button-full" type="button" onClick={handleDemo} disabled={loading} style={{ marginTop: 10 }}>
            Use demo account
          </button>

          <p className="login-demo-note">
            <ShieldCheck size={15} />
            Demo access uses a seeded workspace. Real sign-in uses your API account.
          </p>
          <p className="login-signup">
            {mode === "login" ? (
              <>
                New to Aula?{" "}
                <button type="button" onClick={() => { setMode("register"); setError(null); setNotice(null); }}>
                  Create an account
                </button>
              </>
            ) : (
              <>
                Need access?{" "}
                <button type="button" onClick={() => notify("Your workspace invitation", "Ask your workspace owner for an invitation or join code.", "info")}>
                  Join with an invitation
                </button>
              </>
            )}
          </p>
        </div>
        <footer className="login-form-footer">
          <button type="button">Privacy</button>
          <button type="button">Terms</button>
          <button type="button">Help</button>
          <span>English ⌄</span>
        </footer>
      </section>
    </main>
  );
}
