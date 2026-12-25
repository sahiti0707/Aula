"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Award,
  BarChart3,
  BookOpen,
  CalendarDays,
  CreditCard,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  ClipboardCheck,
  FileText,
  Flame,
  GraduationCap,
  MessageSquare,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Sparkles,
  Store,
  Users,
  X,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Logo } from "@/components/ui/logo";
import { workspaces } from "@/lib/demo-data";
import { cn } from "@/lib/utils";

const studentNav = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/courses", label: "My courses", icon: BookOpen },
  { href: "/classrooms", label: "My classrooms", icon: Users },
  { href: "/ai/summaries", label: "Lesson summaries", icon: FileText },
  { href: "/ai/tutor", label: "AI Tutor", icon: Sparkles },
  { href: "/calendar", label: "Calendar", icon: CalendarDays },
  { href: "/assessments", label: "Assessments", icon: ClipboardCheck },
  { href: "/grades", label: "My grades", icon: GraduationCap },
  { href: "/announcements", label: "Announcements", icon: MessageSquare },
  { href: "/certificates", label: "Certificates", icon: Award },
  { href: "/catalog", label: "Public catalog", icon: Store },
];

const facultyNav = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/courses", label: "Courses", icon: BookOpen },
  { href: "/classrooms", label: "Classrooms", icon: Users },
  { href: "/materials", label: "Materials", icon: FileText },
  { href: "/ai/exam-generator", label: "AI Exam Generator", icon: Sparkles },
  { href: "/ai/question-bank", label: "Question Bank", icon: ShieldCheck },
  { href: "/ai/summaries", label: "AI Summaries", icon: FileText },
  { href: "/calendar", label: "Calendar", icon: CalendarDays },
  { href: "/assessments", label: "Assessments", icon: ClipboardCheck },
  { href: "/grades", label: "Gradebook", icon: GraduationCap },
  { href: "/people", label: "People", icon: Users },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/certificates", label: "Certificates", icon: Award },
  { href: "/announcements", label: "Announcements", icon: MessageSquare },
  { href: "/teaching-assistants", label: "Teaching assistants", icon: Users },
  { href: "/onboarding", label: "Onboarding", icon: CheckCircle2 },
  { href: "/catalog", label: "Public catalog", icon: Store },
  { href: "/billing", label: "Plans & billing", icon: CreditCard },
];

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const pathname = usePathname();
  const { role, workspace, workspaceId, setWorkspaceId, notify } = useDemo();
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const nav =
    role === "student"
      ? studentNav
      : role === "admin"
        ? [...facultyNav, { href: "/admin", label: "Admin console", icon: ShieldCheck }]
        : facultyNav;

  return (
    <>
      <button type="button" className={cn("sidebar-overlay", open && "is-open")} onClick={onClose} aria-label="Close navigation" tabIndex={open ? 0 : -1} />
      <aside className={cn("sidebar", open && "is-open")}>
        <div className="sidebar-brand-row">
          <Logo />
          <button className="sidebar-close icon-button" type="button" onClick={onClose} aria-label="Close navigation"><X size={19} /></button>
        </div>

        <div className="workspace-switcher-wrap">
          <button type="button" className="workspace-switcher" onClick={() => setWorkspaceOpen(!workspaceOpen)} aria-expanded={workspaceOpen}>
            <span className="workspace-monogram" style={{ background: workspace.color }}>{workspace.shortName}</span>
            <span className="workspace-switcher-copy"><strong>{workspace.name}</strong><small>{workspace.plan}</small></span>
            <ChevronDown size={15} className={workspaceOpen ? "rotate-180" : ""} />
          </button>
          {workspaceOpen && (
            <div className="workspace-menu popover">
              <p className="popover-label">Your workspaces</p>
              {workspaces.map((item) => (
                <button key={item.id} type="button" className="workspace-option" onClick={() => { setWorkspaceId(item.id); setWorkspaceOpen(false); notify("Workspace switched", `You are now viewing ${item.name}.`, "info"); }}>
                  <span className="workspace-monogram workspace-monogram-sm" style={{ background: item.color }}>{item.shortName}</span>
                  <span><strong>{item.name}</strong><small>{item.type === "solo" ? "Solo instructor" : "Organization"}</small></span>
                  {item.id === workspaceId && <Check size={16} />}
                </button>
              ))}
              <div className="workspace-menu-footer">Roles and data stay separate in each workspace.</div>
            </div>
          )}
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          <p className="sidebar-section-label">{role === "student" ? "Learning space" : role === "faculty" ? "Teaching space" : "Workspace"}</p>
          {nav.map((item) => {
            const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link key={item.href} href={item.href} onClick={onClose} className={cn("sidebar-link", active && "active")} aria-current={active ? "page" : undefined}>
                <item.icon size={19} strokeWidth={active ? 2.2 : 1.8} />
                <span>{item.label}</span>
                {item.href === "/assessments" && role === "student" && <span className="nav-count">2</span>}
                {item.href === "/grades" && role !== "student" && <span className="nav-count">14</span>}
              </Link>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          {role === "student" && (
            <div className="streak-card">
              <div className="streak-heading"><span className="streak-icon"><Flame size={18} fill="currentColor" /></span><div><strong>12 day streak</strong><small>Your best is 21 days</small></div></div>
              <div className="streak-days" aria-label="Five learning days this week">
                {["M", "T", "W", "T", "F", "S", "S"].map((day, index) => <span key={`${day}-${index}`} className={index < 5 ? "completed" : ""}>{index < 5 ? <Check size={11} /> : day}</span>)}
              </div>
            </div>
          )}
          <nav className="sidebar-secondary" aria-label="Support navigation">
            <button type="button" className="sidebar-link" onClick={() => notify("Aula support", "Email support@aula.demo and we’ll help you get unstuck.", "info")}><CircleHelp size={19} /><span>Help & support</span></button>
            <Link href="/settings" onClick={onClose} className={cn("sidebar-link", pathname === "/settings" && "active")}><Settings size={19} /><span>Settings</span></Link>
          </nav>
          <div className="sidebar-release"><span className="status-dot" />All systems operational<span>R1</span></div>
        </div>
      </aside>
    </>
  );
}
