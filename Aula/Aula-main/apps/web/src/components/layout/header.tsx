"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useSyncExternalStore } from "react";
import {
  Bell,
  BookOpen,
  Check,
  ChevronDown,
  ClipboardCheck,
  GraduationCap,
  LogOut,
  Menu,
  MessageSquareText,
  Moon,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { cn } from "@/lib/utils";
import type { Role } from "@/lib/types";

const pageNames: Record<string, string> = {
  "/": "Overview",
  "/courses": "Courses",
  "/calendar": "Calendar",
  "/assessments": "Assessments",
  "/grades": "Grades",
  "/people": "People",
  "/analytics": "Analytics",
  "/settings": "Settings",
  "/catalog": "Public catalog",
  "/checkout": "Checkout",
  "/billing": "Plans & billing",
  "/certificates": "Certificates",
  "/verify": "Verification",
};

const personas = {
  student: { name: "Dev Malhotra", email: "dev.m@student.northstar.edu", label: "Student" },
  faculty: { name: "Dr. Maya Kapoor", email: "maya@northstar.edu", label: "Faculty" },
  admin: { name: "Leena Shah", email: "leena@northstar.edu", label: "Administrator" },
};

// Hydration-safe "is the client mounted" flag without setState-in-effect:
// getServerSnapshot keeps the first client render identical to the SSR output.
const subscribeNoop = () => () => {};
const getClientSnapshot = () => true;
const getServerSnapshot = () => false;

export function Header({ onMenu, onSearch }: { onMenu: () => void; onSearch: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const { role, setRole, workspace, theme, toggleTheme } = useDemo();
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [unread, setUnread] = useState(3);
  const persona = personas[role];
  const basePath = `/${pathname.split("/")[1]}`;
  const pageName = pageNames[basePath] ?? (pathname.includes("/take") ? "Assessment" : "Course details");
  const mounted = useSyncExternalStore(subscribeNoop, getClientSnapshot, getServerSnapshot);

  function switchRole(nextRole: Role) {
    setRole(nextRole);
    setProfileOpen(false);
    router.push("/");
  }

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button className="mobile-menu icon-button" type="button" onClick={onMenu} aria-label="Open navigation"><Menu size={21} /></button>
        <div className="breadcrumbs"><span>{workspace.name}</span><span className="breadcrumb-separator">/</span><strong>{pageName}</strong></div>
      </div>
      <div className="topbar-actions">
        <button className="search-trigger" type="button" onClick={onSearch}><Search size={17} /><span>Search anything...</span><kbd>⌘ K</kbd></button>
        <button className="icon-button theme-toggle" type="button" onClick={toggleTheme} aria-label={mounted ? (theme === "light" ? "Switch to dark mode" : "Switch to light mode") : "Toggle theme"}>
          {mounted && theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
        </button>
        <div className="topbar-popover-wrap">
          <button className="icon-button notification-button" type="button" onClick={() => { setNotificationsOpen(!notificationsOpen); setProfileOpen(false); }} aria-label={`${unread} unread notifications`} aria-expanded={notificationsOpen}>
            <Bell size={20} />{unread > 0 && <span className="notification-dot">{unread}</span>}
          </button>
          {notificationsOpen && (
            <div className="notification-panel popover">
              <div className="notification-header"><div><h3>Notifications</h3><p>{unread ? `${unread} new updates` : "You’re all caught up"}</p></div><button type="button" onClick={() => setUnread(0)}>Mark all read</button></div>
              <div className="notification-list">
                <Link href="/assessments" onClick={() => setNotificationsOpen(false)} className={cn("notification-item", unread > 0 && "unread")}>
                  <span className="notification-type type-orange"><ClipboardCheck size={18} /></span><span><strong>Quiz due tonight</strong><p>Interaction design principles closes at 11:59 PM.</p><small>18 minutes ago</small></span>
                </Link>
                <Link href="/courses/course-hci" onClick={() => setNotificationsOpen(false)} className={cn("notification-item", unread > 0 && "unread")}>
                  <span className="notification-type type-green"><MessageSquareText size={18} /></span><span><strong>Feedback from Dr. Kapoor</strong><p>“Strong observations. Now connect them to a principle.”</p><small>2 hours ago</small></span>
                </Link>
                <Link href="/calendar" onClick={() => setNotificationsOpen(false)} className={cn("notification-item", unread > 0 && "unread")}>
                  <span className="notification-type type-blue"><Sparkles size={18} /></span><span><strong>Live class starts at 10:30</strong><p>Design critique: research synthesis.</p><small>Today, 8:00 AM</small></span>
                </Link>
              </div>
              <button type="button" className="notification-footer" onClick={() => { setUnread(0); setNotificationsOpen(false); }}>View all notifications</button>
            </div>
          )}
        </div>
        <span className="topbar-divider" />
        <div className="topbar-popover-wrap">
          <button className="profile-trigger" type="button" onClick={() => { setProfileOpen(!profileOpen); setNotificationsOpen(false); }} aria-expanded={profileOpen}>
            <Avatar name={persona.name} src={role === "faculty" ? "/images/maya.jpg" : undefined} size="sm" color={role === "admin" ? "#eee4f0" : "#f0e5d8"} />
            <span className="profile-trigger-copy"><strong>{persona.name}</strong><small>{persona.label}</small></span>
            <ChevronDown size={14} />
          </button>
          {profileOpen && (
            <div className="profile-menu popover">
              <div className="profile-menu-head"><Avatar name={persona.name} src={role === "faculty" ? "/images/maya.jpg" : undefined} /><div><strong>{persona.name}</strong><small>{persona.email}</small></div></div>
              <div className="profile-menu-section">
                <p className="popover-label">Preview workspace as</p>
                {([
                  { id: "student" as Role, label: "Student", icon: GraduationCap, description: "Learning and assessments" },
                  { id: "faculty" as Role, label: "Faculty", icon: BookOpen, description: "Courses and grading" },
                  { id: "admin" as Role, label: "Administrator", icon: ShieldCheck, description: "People and workspace" },
                ]).map((item) => <button type="button" key={item.id} className="role-option" onClick={() => switchRole(item.id)}><span className="role-option-icon"><item.icon size={17} /></span><span><strong>{item.label}</strong><small>{item.description}</small></span>{role === item.id && <Check size={16} />}</button>)}
              </div>
              <div className="profile-menu-links">
                <Link href="/settings" onClick={() => setProfileOpen(false)}><Settings size={17} />Account settings</Link>
                <Link href="/login"><LogOut size={17} />Sign out of demo</Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
