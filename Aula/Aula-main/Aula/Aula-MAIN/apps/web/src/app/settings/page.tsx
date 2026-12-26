"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Bell,
  Check,
  KeyRound,
  LogOut,
  Moon,
  RotateCcw,
  ShieldCheck,
  Sun,
  UserRound,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { PageHeader } from "@/components/ui/page-header";
import { workspaces } from "@/lib/demo-data";
import type { Role } from "@/lib/types";
import { cn, initials } from "@/lib/utils";

const sections = [
  { id: "appearance", label: "Appearance", icon: Sun },
  { id: "account", label: "Account", icon: UserRound },
  { id: "notifications", label: "Notifications", icon: Bell },
  { id: "security", label: "Security", icon: ShieldCheck },
];

const roles: Role[] = ["student", "faculty", "admin"];

export default function SettingsPage() {
  const {
    role,
    setRole,
    workspace,
    workspaceId,
    setWorkspaceId,
    theme,
    setTheme,
    notify,
    resetDemo,
  } = useDemo();
  const router = useRouter();
  const [activeSection, setActiveSection] = useState("appearance");
  const [emailUpdates, setEmailUpdates] = useState(true);
  const [deadlineReminders, setDeadlineReminders] = useState(true);
  const [weeklyDigest, setWeeklyDigest] = useState(false);

  function goToSection(id: string) {
    setActiveSection(id);
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function handleLogout() {
    window.localStorage.removeItem("lms_demo_session");
    router.push("/login");
    notify("Logged out", "You have been signed out successfully.");
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Workspace preferences"
        title="Settings"
        description="Manage your appearance, account, notifications, and security preferences."
      />

      <div className="settings-layout">
        <nav className="settings-nav" aria-label="Settings sections">
          {sections.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              className={cn(activeSection === id && "active")}
              onClick={() => goToSection(id)}
            >
              <Icon size={16} />
              <span>{label}</span>
              <Check size={13} className={cn("opacity-0", activeSection === id && "opacity-100")} />
            </button>
          ))}

          <div className="settings-workspace-card">
            <span className="workspace-monogram" style={{ background: workspace?.color ?? "var(--brand)" }}>{initials(workspace?.name ?? "Northstar Institute")}</span>
            <strong>{workspace?.name ?? "Northstar Institute"}</strong>
            <span>Your workspace</span>
            <span className="badge badge-green">Active</span>
          </div>
        </nav>

        <div className="settings-content">
          <section id="appearance" className="settings-section">
            <div className="settings-section-heading">
              <h2>Appearance</h2>
              <p>Choose how Aula looks on this device.</p>
            </div>
            <div className="settings-option-grid">
              <button
                type="button"
                className={cn("settings-option-card", theme === "light" && "active")}
                onClick={() => setTheme("light")}
              >
                <span className="settings-option-icon"><Sun size={18} /></span>
                <strong>Light</strong>
                <small>Bright and focused for daytime work.</small>
                {theme === "light" && <Check size={15} className="settings-option-check" />}
              </button>
              <button
                type="button"
                className={cn("settings-option-card", theme === "dark" && "active")}
                onClick={() => setTheme("dark")}
              >
                <span className="settings-option-icon"><Moon size={18} /></span>
                <strong>Dark</strong>
                <small>Easy on the eyes in low light.</small>
                {theme === "dark" && <Check size={15} className="settings-option-check" />}
              </button>
            </div>
          </section>

          <section id="account" className="settings-section">
            <div className="settings-section-heading">
              <h2>Account</h2>
              <p>Your profile and workspace membership.</p>
            </div>
            <div className="profile-photo-setting">
              <span className="workspace-monogram" style={{ background: "var(--brand)" }}>{initials("Dev Kapoor")}</span>
              <div>
                <strong>Dev Kapoor</strong>
                <p>dev.kapoor@northstar.edu</p>
                <button type="button" className="button button-secondary" onClick={() => notify("Profile photo", "Avatar uploads are available in the full product.", "info")}>
                  Change photo
                </button>
              </div>
            </div>
            <label className="field">
              <span>Role</span>
              <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
                {roles.map((item) => <option key={item} value={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Workspace</span>
              <select value={workspaceId} onChange={(event) => setWorkspaceId(event.target.value)}>
                {workspaces.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
          </section>

          <section id="notifications" className="settings-section">
            <div className="settings-section-heading">
              <h2>Notifications</h2>
              <p>Decide what you want to hear about.</p>
            </div>
            <div className="notification-delivery-card">
              <Bell size={18} />
              <div>
                <strong>Delivery preferences</strong>
                <span>In-app notifications are always on for important updates.</span>
              </div>
            </div>
            <label className="toggle-row">
              <span><strong>Email updates</strong><small>News about courses and workspace activity.</small></span>
              <input type="checkbox" role="switch" checked={emailUpdates} onChange={() => setEmailUpdates((value) => !value)} />
            </label>
            <label className="toggle-row">
              <span><strong>Deadline reminders</strong><small>A reminder before assessments are due.</small></span>
              <input type="checkbox" role="switch" checked={deadlineReminders} onChange={() => setDeadlineReminders((value) => !value)} />
            </label>
            <label className="toggle-row">
              <span><strong>Weekly digest</strong><small>A summary of your progress every Monday.</small></span>
              <input type="checkbox" role="switch" checked={weeklyDigest} onChange={() => setWeeklyDigest((value) => !value)} />
            </label>
            <div className="settings-save-bar">
              <span>Changes are saved on this device.</span>
              <button type="button" className="button button-primary" onClick={() => notify("Preferences saved", "Your notification preferences have been updated.")}>
                Save preferences
              </button>
            </div>
          </section>

          <section id="security" className="settings-section">
            <div className="settings-section-heading">
              <h2>Security</h2>
              <p>Keep your account protected.</p>
            </div>
            <div className="security-action-row">
              <span className="security-action-icon"><ShieldCheck size={18} /></span>
              <div><strong>Two-factor authentication</strong><p>Add an extra layer of security to your account.</p></div>
              <button type="button" className="button button-secondary" onClick={() => router.push("/mfa")}>Manage</button>
            </div>
            <div className="security-action-row">
              <span className="security-action-icon"><KeyRound size={18} /></span>
              <div><strong>Password</strong><p>Update your password to keep your account safe.</p></div>
              <button type="button" className="button button-secondary" onClick={() => notify("Coming soon", "Password changes will be available in the full product.", "info")}>Change</button>
            </div>
            <div className="security-action-row">
              <span className="security-action-icon"><LogOut size={18} /></span>
              <div><strong>Sign out</strong><p>End your session on this device.</p></div>
              <button type="button" className="button button-secondary" onClick={handleLogout}>Sign out</button>
            </div>
          </section>

          <section className="settings-section demo-danger-zone">
            <div>
              <h2>Reset demo data</h2>
              <p>Restore courses, progress, messages, and preferences to their original sample state.</p>
            </div>
            <button type="button" className="button button-danger" onClick={resetDemo}>
              <RotateCcw size={16} />
              Reset demo
            </button>
          </section>
        </div>
      </div>
    </div>
  );
}
