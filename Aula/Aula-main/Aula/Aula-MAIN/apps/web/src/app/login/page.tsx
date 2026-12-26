"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { ArrowRight, BookOpen, Check, Eye, EyeOff, GraduationCap, LockKeyhole, Mail, ShieldCheck, Sparkles, Users } from "lucide-react";
import { Logo } from "@/components/ui/logo";
import { useDemo } from "@/components/providers/demo-provider";
import type { Role } from "@/lib/types";
import { cn } from "@/lib/utils";
import { workspaces } from "@/lib/demo-data";

export default function LoginPage() {
  const router = useRouter();
  const { setRole, setWorkspaceId, notify } = useDemo();
  const [email, setEmail] = useState("dev.m@student.northstar.edu");
  const [password, setPassword] = useState("demo1234");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);

  // Email → role + workspace mapping for the demo
  function mapEmailToRole(email: string): { role: Role; workspaceId: string } {
    const studentEmail = "dev.m@student.northstar.edu";
    const facultyEmail = "maya@northstar.edu";
    const adminEmail = "leena@northstar.edu";

    if (email === studentEmail) return { role: "student", workspaceId: workspaces[0].id };
    if (email === facultyEmail) return { role: "faculty", workspaceId: workspaces[1].id };
    if (email === adminEmail) return { role: "admin", workspaceId: workspaces[1].id };
    // Default to student for any other email
    return { role: "student", workspaceId: workspaces[0].id };
  }

  function signIn(event: FormEvent) {
    event.preventDefault();
    if (!email || !password) return;
    setLoading(true);
    const { role, workspaceId } = mapEmailToRole(email);
    setRole(role);
    setWorkspaceId(workspaceId);
    notify("Welcome to Aula", `You’re previewing the ${role} experience.`, "info");
    router.push("/");
  }

  return <main className="login-page"><section className="login-showcase"><div className="login-showcase-top"><Logo light /><span><ShieldCheck size={15} />Secure workspace</span></div><div className="login-showcase-copy"><p className="eyebrow">One place for every learning moment</p><h1>Make space for<br /><em>meaningful learning.</em></h1><p>Courses, conversations, assessments, and progress—thoughtfully connected for learners and educators.</p><div className="login-benefits"><span><Check size={15} />Learn at your own rhythm</span><span><Check size={15} />Give feedback that moves people forward</span><span><Check size={15} />Keep every workspace private and organized</span></div></div><div className="login-preview-card"><div className="login-preview-image"><Image src="/images/course-design.jpg" alt="" fill sizes="220px" loading="eager" fetchPriority="high" /></div><div><span>CONTINUE LEARNING</span><strong>Human–Computer Interaction</strong><p>Module 2 · From insights to design principles</p><div><i><b /></i><span>68%</span></div></div><BookOpen size={20} /></div><footer><span>Trusted by learning teams at</span><div><strong>NORTHSTAR</strong><strong>fieldwork.</strong><strong>MERIDIAN</strong></div></footer><span className="login-decoration login-decoration-one" /><span className="login-decoration login-decoration-two" /></section><section className="login-form-side"><div className="login-mobile-logo"><Logo /></div><div className="login-form-container"><div className="login-heading"><span className="login-spark"><Sparkles size={20} /></span><h2>Welcome back</h2><p>Sign in to your Aula workspace to continue.</p></div><p className="login-subtle">Your role and workspace are determined by your email address below.</p><form onSubmit={signIn} className="login-form"><label className="field"><span>Email address</span><div className="input-with-icon"><Mail size={17} /><input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div></label><label className="field"><span>Password</span><div className="input-with-icon password-input"><LockKeyhole size={17} /><input type={showPassword ? "text" : "password"} required value={password} onChange={(event) => setPassword(event.target.value)} /><button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label><div className="login-form-options"><label><input type="checkbox" defaultChecked />Keep me signed in</label><button type="button" onClick={() => notify("Reset link sent", "In the local demo, use any password to continue.", "info")}>Forgot password?</button></div><button className="button button-primary button-lg button-full" type="submit" disabled={loading}>{loading ? "Opening your workspace…" : "Enter Aula"}<ArrowRight size={17} /></button></form><div className="login-divider"><span>or</span></div><button className="button button-secondary button-full google-button" type="button" onClick={() => notify("Google sign-in", "Google OAuth is planned for R1.1. Use the demo sign-in for now.", "info")}><span className="google-g">G</span>Continue with Google</button><p className="login-demo-note"><ShieldCheck size={15} />Interactive demo · Any password works. No real account is created.</p><p className="login-signup">New to Aula? <button type="button" onClick={() => notify("Your workspace invitation", "Ask your workspace owner for an invitation or join code.", "info")}>Join with an invitation</button></p></div><footer className="login-form-footer"><button type="button">Privacy</button><button type="button">Terms</button><button type="button">Help</button><span>English <ChevronDownIcon /></span></footer></section></main>;
}

function ChevronDownIcon() { return <span aria-hidden="true">⌄</span>; }
