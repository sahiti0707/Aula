"use client";

import { type FormEvent, useEffect, useMemo, useState } from "react";
import {
  ChevronRight,
  Clipboard,
  Copy,
  Download,
  FolderKanban,
  Loader2,
  Mail,
  MoreHorizontal,
  Search,
  ShieldCheck,
  Upload,
  UserCheck,
  UserPlus,
  Users,
  UsersRound,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import {
  getWorkspaceName,
  invitePeople,
  listMembers,
  updateMemberRole,
  type BackendMember,
  type InvitationResult,
} from "@/lib/api/people";
import type { Member } from "@/lib/types";
import { cn } from "@/lib/utils";

const PALETTE = ["#4f46e5", "#0f766e", "#b45309", "#be123c", "#4338ca", "#0369a1"];
const ROLE_FROM_BACKEND: Record<string, Member["role"]> = {
  owner: "Owner",
  admin: "Admin",
  faculty: "Faculty",
  student: "Student",
};

function initials(name: string): string {
  return name.split(/\s+/).map((part) => part[0] ?? "").join("").slice(0, 2).toUpperCase();
}

function mapMembers(rows: BackendMember[]): Member[] {
  return rows.map((row, index) => ({
    id: row.userId,
    name: row.fullName,
    email: row.email,
    initials: initials(row.fullName),
    role: ROLE_FROM_BACKEND[row.role] ?? "Student",
    status: row.status === "active" ? "Active" : row.status === "invited" ? "Invited" : "Pending",
    lastActive: row.joinedAt ? new Date(row.joinedAt).toLocaleDateString() : "—",
    courses: 0,
    color: PALETTE[index % PALETTE.length],
  }));
}

export default function PeoplePage() {
  const { role, notify } = useDemo();
  const [workspaceName, setWorkspaceName] = useState("Workspace");
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState("Members");
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("All roles");
  const [inviteOpen, setInviteOpen] = useState(false);
  const [emails, setEmails] = useState("");
  const [inviteRole, setInviteRole] = useState<"Student" | "Faculty" | "Admin">("Student");
  const [message, setMessage] = useState("");
  const [lastInvites, setLastInvites] = useState<InvitationResult | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (role === "student") return;
    let active = true;
    Promise.all([getWorkspaceName(), listMembers()])
      .then(([name, rows]) => {
        if (!active) return;
        setWorkspaceName(name);
        setMembers(mapMembers(rows));
        setError(null);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load members.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [role]);

  const filtered = useMemo(
    () =>
      members.filter((member) => {
        const matchesQuery = `${member.name} ${member.email}`.toLowerCase().includes(query.toLowerCase());
        const matchesRole = roleFilter === "All roles" || member.role === roleFilter;
        const matchesTab = tab === "Invitations" ? member.status !== "Active" : true;
        return matchesQuery && matchesRole && matchesTab;
      }),
    [members, query, roleFilter, tab],
  );

  if (role === "student") {
    return <EmptyState icon={ShieldCheck} title="Workspace access required" description="People management is available to faculty and workspace administrators. Your own enrollments are under My courses." />;
  }

  async function sendInvites(event: FormEvent) {
    event.preventDefault();
    const list = emails.split(/[\n,;]+/).map((email) => email.trim()).filter((email) => email.includes("@"));
    if (!list.length) return;
    setBusy(true);
    try {
      const result = await invitePeople(list, inviteRole.toLowerCase() as "admin" | "faculty" | "student");
      setLastInvites(result);
      notify("Invitations sent", `${result.created.length} created, ${result.skipped.length} skipped.`);
      setEmails("");
      setMessage("");
      setInviteOpen(false);
      setTab("Invitations");
    } catch (err) {
      notify("Invite failed", err instanceof Error ? err.message : "Unknown error");
    } finally {
      setBusy(false);
    }
  }

  async function changeRole(member: Member, nextRole: Member["role"]) {
    if (nextRole === "Owner" || member.role === nextRole) return;
    try {
      await updateMemberRole(member.id, nextRole.toLowerCase() as "admin" | "faculty" | "student");
      setMembers((current) => current.map((item) => (item.id === member.id ? { ...item, role: nextRole } : item)));
      notify("Role updated", `${member.name} is now ${nextRole}.`);
    } catch (err) {
      notify("Could not update role", err instanceof Error ? err.message : "Unknown error");
    }
  }

  const activeCount = members.filter((member) => member.status === "Active").length;
  const pendingCount = lastInvites?.created.length ?? members.filter((member) => member.status !== "Active").length;

  return (
    <div>
      <PageHeader eyebrow="Workspace administration" title="People" description={`Manage memberships, invitations, groups, and how learners join ${workspaceName}.`} actions={<><button className="button button-secondary" type="button" onClick={() => notify("Import template downloaded", "Add one email and role per row, then upload the CSV.", "info")}><Upload size={17} />Import CSV</button><button className="button button-primary" type="button" onClick={() => setInviteOpen(true)}><UserPlus size={17} />Invite people</button></>} />

      <section className="metric-grid people-metrics">
        <article className="metric-card"><span className="metric-icon metric-icon-green"><UsersRound size={20} /></span><div><p>Total members</p><strong>{members.length}</strong><span className="metric-note">In this workspace</span></div></article>
        <article className="metric-card"><span className="metric-icon metric-icon-blue"><UserCheck size={20} /></span><div><p>Active members</p><strong>{activeCount}</strong><span className="metric-note positive">{members.length ? Math.round((activeCount / members.length) * 100) : 0}% of members</span></div></article>
        <article className="metric-card"><span className="metric-icon metric-icon-orange"><Mail size={20} /></span><div><p>Pending invitations</p><strong>{pendingCount}</strong><span className="metric-note">Invites expire after 7 days</span></div></article>
      </section>

      <section className="workspace-join-banner"><div><span className="workspace-join-icon"><Copy size={20} /></span><div><strong>Workspace join code</strong><p>Share this code with verified members. Policy acceptance is required.</p></div></div><button type="button" onClick={() => { navigator.clipboard?.writeText("NORTHSTAR26"); notify("Join code copied", "NORTHSTAR26 is ready to share."); }}><span>NORTHSTAR26</span><Clipboard size={16} />Copy</button><button className="text-link" type="button" onClick={() => setTab("Join policy")}>Join settings<ChevronRight size={15} /></button></section>

      <div className="list-toolbar people-toolbar">
        <div className="filter-tabs" role="tablist">
          {["Members", "Invitations", "Groups", "Join policy"].map((item) => (
            <button key={item} type="button" role="tab" aria-selected={tab === item} className={cn(tab === item && "active")} onClick={() => setTab(item)}>{item}{item === "Invitations" && pendingCount > 0 && <span>{pendingCount}</span>}</button>
          ))}
        </div>
        {(tab === "Members" || tab === "Invitations") && (
          <div className="people-filters">
            <label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search people" /></label>
            <select value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)} aria-label="Filter by role"><option>All roles</option><option>Student</option><option>Faculty</option><option>Admin</option><option>Owner</option></select>
            <button className="icon-button" type="button" aria-label="Export members" onClick={() => notify("Member list exported", "Your filtered member CSV is ready.")}><Download size={17} /></button>
          </div>
        )}
      </div>

      {(tab === "Members" || tab === "Invitations") && (
        loading ? (
          <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading people…</div>
        ) : error ? (
          <div className="commerce-error">{error}</div>
        ) : (
          <div className="data-table-wrap people-table-wrap">
            <table className="data-table people-table">
              <thead><tr><th>Member</th><th>Role</th><th>Status</th><th>Courses</th><th>Joined</th><th><span className="sr-only">Actions</span></th></tr></thead>
              <tbody>
                {filtered.map((member) => (
                  <tr key={member.id}>
                    <td><span className="table-person"><Avatar name={member.name} size="sm" color={member.color} /><span><strong>{member.name}</strong><small>{member.email}</small></span></span></td>
                    <td>
                      {member.role === "Owner" ? (
                        <Badge tone="green">Owner</Badge>
                      ) : (
                        <select className="role-table-select" value={member.role} onChange={(event) => changeRole(member, event.target.value as Member["role"])} aria-label={`Role for ${member.name}`}>
                          <option>Student</option><option>Faculty</option><option>Admin</option>
                        </select>
                      )}
                    </td>
                    <td><Badge tone={member.status === "Active" ? "green" : member.status === "Pending" ? "orange" : "blue"} dot>{member.status}</Badge></td>
                    <td>{member.courses}</td>
                    <td>{member.lastActive}</td>
                    <td><button className="icon-button" type="button" aria-label={`Actions for ${member.name}`} onClick={() => notify("Member actions", `Manage ${member.name}'s enrollments, status, and workspace access.`, "info")}><MoreHorizontal size={18} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && <div className="table-empty">{tab === "Invitations" ? "No pending invitations to show." : `No people match “${query}”.`}</div>}
          </div>
        )
      )}

      {tab === "Invitations" && lastInvites && (
        <div className="panel rounded-xl p-4" style={{ marginTop: 16 }}>
          <h3 className="font-semibold mb-2">Latest invitation batch</h3>
          <p className="text-sm">Created: {lastInvites.created.map((item) => item.email).join(", ") || "none"}</p>
          {lastInvites.skipped.length > 0 && <p className="text-sm text-muted">Skipped: {lastInvites.skipped.map((item) => `${item.email} (${item.reason})`).join(", ")}</p>}
          <p className="text-xs text-muted mt-1">Delivery: {lastInvites.delivery}</p>
        </div>
      )}

      {tab === "Groups" && (
        <section className="groups-section"><div className="section-heading"><div><h2>Groups & cohorts</h2><p>Organize departments, batches, and sections for faster enrollment.</p></div><button className="button button-primary button-sm" type="button" onClick={() => notify("Group created", "A new custom group is ready to rename and populate.")}><UserPlus size={15} />New group</button></div><div className="group-grid">{[{ name: "Design · Batch 2027", kind: "Batch", count: 86, color: "green" }, { name: "Computer Science · Year 2", kind: "Department", count: 124, color: "blue" }, { name: "Business · Section A", kind: "Section", count: 68, color: "orange" }].map((group) => <button type="button" className="group-card" key={group.name} onClick={() => notify(group.name, `${group.count} members · Enrollment and access grants can be assigned to this group.`, "info")}><span className={`metric-icon metric-icon-${group.color}`}><FolderKanban size={20} /></span><div><strong>{group.name}</strong><span>{group.kind} · {group.count} members</span></div><ChevronRight size={17} /></button>)}</div></section>
      )}

      {tab === "Join policy" && (
        <section className="join-policy-layout"><div className="policy-editor"><div className="section-heading"><div><h2>Membership policy</h2><p>Members must accept the current version before joining.</p></div><Badge tone="green">Version 3 · Current</Badge></div><label className="field"><span>Policy title</span><input defaultValue={`${workspaceName} learning community policy`} /></label><label className="field"><span>Policy content</span><textarea rows={10} defaultValue={"By joining, you agree to use your own identity, follow the academic integrity policy, respect other learners and faculty, and use course content only for your own learning."} /></label><div className="settings-action-row"><span><ShieldCheck size={16} />Acceptance records include policy version, time, and network metadata.</span><button className="button button-primary" type="button" onClick={() => notify("Policy version 4 published", "New members will now accept this version when joining.")}>Publish new version</button></div></div></section>
      )}

      <Modal open={inviteOpen} onClose={() => setInviteOpen(false)} title={`Invite people to ${workspaceName}`} description="Invitations are workspace-scoped and include the current membership policy." size="lg">
        <form className="form-stack" onSubmit={sendInvites}>
          <label className="field"><span>Email addresses</span><textarea autoFocus required rows={5} value={emails} onChange={(event) => setEmails(event.target.value)} placeholder={"ada@northstar.edu, grace@northstar.edu\nOr paste one address per line"} /><small className="field-hint">Separate multiple addresses with commas or new lines.</small></label>
          <label className="field"><span>Workspace role</span><select value={inviteRole} onChange={(event) => setInviteRole(event.target.value as "Student" | "Faculty" | "Admin")}><option value="Student">Student — learn and attempt assessments</option><option value="Faculty">Faculty — create and run courses</option><option value="Admin">Admin — manage workspace and members</option></select></label>
          <label className="field"><span>Personal note <small>Optional</small></span><textarea rows={3} value={message} onChange={(event) => setMessage(event.target.value)} placeholder={`Welcome to ${workspaceName}…`} /></label>
          <div className="invite-summary"><Users size={18} /><span><strong>{emails.split(/[\n,;]+/).filter((email) => email.includes("@")).length} recipients</strong>Invites expire after 7 days. You can revoke them at any time.</span></div>
          <div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setInviteOpen(false)}>Cancel</button><button type="submit" className="button button-primary" disabled={busy || !emails.includes("@")}>{busy ? <Loader2 size={16} className="animate-spin" /> : <Mail size={16} />}Send invitations</button></div>
        </form>
      </Modal>
    </div>
  );
}
