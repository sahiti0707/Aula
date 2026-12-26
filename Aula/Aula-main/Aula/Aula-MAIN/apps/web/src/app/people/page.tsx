"use client";

import { type FormEvent, useMemo, useState } from "react";
import {
  Check,
  ChevronRight,
  Clipboard,
  Copy,
  Download,
  FolderKanban,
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
import type { Member } from "@/lib/types";
import { cn } from "@/lib/utils";

export default function PeoplePage() {
  const { role, members, inviteMembers, updateMember, notify } = useDemo();
  const [tab, setTab] = useState("Members");
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("All roles");
  const [inviteOpen, setInviteOpen] = useState(false);
  const [emails, setEmails] = useState("");
  const [inviteRole, setInviteRole] = useState<Member["role"]>("Student");
  const [message, setMessage] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const filtered = useMemo(() => members.filter((member) => {
    const matchesQuery = `${member.name} ${member.email}`.toLowerCase().includes(query.toLowerCase());
    const matchesRole = roleFilter === "All roles" || member.role === roleFilter;
    const matchesTab = tab === "Invitations" ? member.status === "Invited" || member.status === "Pending" : true;
    return matchesQuery && matchesRole && matchesTab;
  }), [members, query, roleFilter, tab]);

  if (role === "student") return <EmptyState icon={ShieldCheck} title="Workspace access required" description="People management is available to faculty and workspace administrators. Your own enrollments are under My courses." />;

  function sendInvites(event: FormEvent) {
    event.preventDefault();
    const list = emails.split(/[\n,;]+/).map((email) => email.trim()).filter((email) => email.includes("@"));
    if (!list.length) return;
    inviteMembers(list, inviteRole);
    setEmails(""); setMessage(""); setInviteOpen(false); setTab("Invitations");
  }

  return <div>
    <PageHeader eyebrow="Workspace administration" title="People" description="Manage memberships, invitations, groups, and how learners join Northstar Academy." actions={<><button className="button button-secondary" type="button" onClick={() => notify("Import template downloaded", "Add one email and role per row, then upload the CSV.", "info")}><Upload size={17} />Import CSV</button><button className="button button-primary" type="button" onClick={() => setInviteOpen(true)}><UserPlus size={17} />Invite people</button></>} />
    <section className="metric-grid people-metrics"><article className="metric-card"><span className="metric-icon metric-icon-green"><UsersRound size={20} /></span><div><p>Total members</p><strong>1,248</strong><span className="metric-note">Across 6 groups</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-blue"><UserCheck size={20} /></span><div><p>Active this week</p><strong>892</strong><span className="metric-note positive">71% of all members</span></div></article><article className="metric-card"><span className="metric-icon metric-icon-orange"><Mail size={20} /></span><div><p>Pending invitations</p><strong>{members.filter((member) => member.status !== "Active").length + 21}</strong><span className="metric-note">12 expire this week</span></div></article></section>
    <section className="workspace-join-banner"><div><span className="workspace-join-icon"><Copy size={20} /></span><div><strong>Workspace join code</strong><p>Share this code with verified Northstar members. Policy acceptance is required.</p></div></div><button type="button" onClick={() => { navigator.clipboard?.writeText("NORTHSTAR26"); notify("Join code copied", "NORTHSTAR26 is ready to share."); }}><span>NORTHSTAR26</span><Clipboard size={16} />Copy</button><button className="text-link" type="button" onClick={() => setTab("Join policy")}>Join settings<ChevronRight size={15} /></button></section>
    <div className="list-toolbar people-toolbar"><div className="filter-tabs" role="tablist">{["Members", "Invitations", "Groups", "Join policy"].map((item) => <button key={item} type="button" role="tab" aria-selected={tab === item} className={cn(tab === item && "active")} onClick={() => setTab(item)}>{item}{item === "Invitations" && <span>{members.filter((member) => member.status !== "Active").length}</span>}</button>)}</div>{(tab === "Members" || tab === "Invitations") && <div className="people-filters"><label className="inline-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search people" /></label><select value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)} aria-label="Filter by role"><option>All roles</option><option>Student</option><option>Faculty</option><option>Admin</option></select><button className="icon-button" type="button" aria-label="Export members" onClick={() => notify("Member list exported", "Your filtered member CSV is ready.")}><Download size={17} /></button></div>}</div>
    {(tab === "Members" || tab === "Invitations") && <>
      {selected.length > 0 && <div className="bulk-action-bar"><strong>{selected.length} selected</strong><button type="button" onClick={() => { selected.forEach((id) => updateMember(id, { status: "Active" })); setSelected([]); }}>Activate</button><button type="button" onClick={() => { notify("Reminder sent", `Invitations were re-sent to ${selected.length} people.`); setSelected([]); }}>Resend invite</button><button type="button" onClick={() => setSelected([])}>Clear</button></div>}
      <div className="data-table-wrap people-table-wrap"><table className="data-table people-table"><thead><tr><th><input type="checkbox" aria-label="Select all visible members" checked={filtered.length > 0 && selected.length === filtered.length} onChange={(event) => setSelected(event.target.checked ? filtered.map((member) => member.id) : [])} /></th><th>Member</th><th>Role</th><th>Status</th><th>Courses</th><th>Last active</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>{filtered.map((member) => <tr key={member.id}><td><input type="checkbox" aria-label={`Select ${member.name}`} checked={selected.includes(member.id)} onChange={(event) => setSelected((current) => event.target.checked ? [...current, member.id] : current.filter((id) => id !== member.id))} /></td><td><span className="table-person"><Avatar name={member.name} size="sm" color={member.color} /><span><strong>{member.name}</strong><small>{member.email}</small></span></span></td><td><select className="role-table-select" value={member.role} onChange={(event) => updateMember(member.id, { role: event.target.value as Member["role"] })} aria-label={`Role for ${member.name}`}><option>Student</option><option>Faculty</option><option>Admin</option><option>Owner</option></select></td><td><Badge tone={member.status === "Active" ? "green" : member.status === "Pending" ? "orange" : "blue"} dot>{member.status}</Badge></td><td>{member.courses}</td><td>{member.lastActive}</td><td><button className="icon-button" type="button" aria-label={`Actions for ${member.name}`} onClick={() => notify("Member actions", `Manage ${member.name}'s enrollments, status, and workspace access.`, "info")}><MoreHorizontal size={18} /></button></td></tr>)}</tbody></table>{filtered.length === 0 && <div className="table-empty">No people match the current filters.</div>}</div><div className="table-pagination"><span>Showing {filtered.length} of 1,248 members</span><div><button type="button" disabled>Previous</button><button type="button" className="active">1</button><button type="button" onClick={() => notify("Demo page", "The local demo includes one page of representative members.", "info")}>2</button><button type="button" onClick={() => notify("Demo page", "The local demo includes one page of representative members.", "info")}>3</button><button type="button" onClick={() => notify("Demo page", "The local demo includes one page of representative members.", "info")}>Next</button></div></div>
    </>}
    {tab === "Groups" && <section className="groups-section"><div className="section-heading"><div><h2>Groups & cohorts</h2><p>Organize departments, batches, and sections for faster enrollment.</p></div><button className="button button-primary button-sm" type="button" onClick={() => notify("Group created", "A new custom group is ready to rename and populate.")}><UserPlus size={15} />New group</button></div><div className="group-grid">{[{ name: "Design · Batch 2027", kind: "Batch", count: 86, color: "green" }, { name: "Computer Science · Year 2", kind: "Department", count: 124, color: "blue" }, { name: "Business · Section A", kind: "Section", count: 68, color: "orange" }, { name: "Environmental Science", kind: "Department", count: 92, color: "purple" }, { name: "Faculty & course staff", kind: "Custom", count: 24, color: "green" }, { name: "New student orientation", kind: "Custom", count: 148, color: "blue" }].map((group) => <button type="button" className="group-card" key={group.name} onClick={() => notify(group.name, `${group.count} members · Enrollment and access grants can be assigned to this group.`, "info")}><span className={`metric-icon metric-icon-${group.color}`}><FolderKanban size={20} /></span><div><strong>{group.name}</strong><span>{group.kind} · {group.count} members</span></div><ChevronRight size={17} /></button>)}</div></section>}
    {tab === "Join policy" && <section className="join-policy-layout"><div className="policy-editor"><div className="section-heading"><div><h2>Membership policy</h2><p>Members must accept the current version before joining.</p></div><Badge tone="green">Version 3 · Current</Badge></div><label className="field"><span>Policy title</span><input defaultValue="Northstar Academy learning community policy" /></label><label className="field"><span>Policy content</span><textarea rows={12} defaultValue={"Welcome to Northstar Academy’s learning workspace.\n\nBy joining, you agree to:\n• Use your own identity and keep your credentials secure.\n• Follow the academy’s academic integrity policy.\n• Respect other learners, faculty, and course materials.\n• Use course content only for your own learning.\n\nYour membership activity, assessment attempts, and policy acceptance are recorded to provide and secure the learning service."} /></label><div className="settings-action-row"><span><ShieldCheck size={16} />Acceptance records include policy version, time, and network metadata.</span><button className="button button-primary" type="button" onClick={() => notify("Policy version 4 published", "New members will now accept this version when joining.")}>Publish new version</button></div></div><aside className="policy-side"><ShieldCheck size={26} /><h3>Safe by default</h3><p>Invitation links and join codes never activate a membership without the required acceptance.</p><div><Check size={15} />Versioned acceptance</div><div><Check size={15} />Expiring invitations</div><div><Check size={15} />Workspace-scoped roles</div><div><Check size={15} />Privileged action audit</div></aside></section>}
    <Modal open={inviteOpen} onClose={() => setInviteOpen(false)} title="Invite people to Northstar" description="Invitations are workspace-scoped and include the current membership policy." size="lg"><form className="form-stack" onSubmit={sendInvites}><label className="field"><span>Email addresses</span><textarea autoFocus required rows={5} value={emails} onChange={(event) => setEmails(event.target.value)} placeholder={"ada@northstar.edu, grace@northstar.edu\nOr paste one address per line"} /><small className="field-hint">Separate multiple addresses with commas or new lines.</small></label><label className="field"><span>Workspace role</span><select value={inviteRole} onChange={(event) => setInviteRole(event.target.value as Member["role"])}><option value="Student">Student — learn and attempt assessments</option><option value="Faculty">Faculty — create and run courses</option><option value="Admin">Admin — manage workspace and members</option></select></label><label className="field"><span>Personal note <small>Optional</small></span><textarea rows={3} value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Welcome to Northstar Academy…" /></label><div className="invite-summary"><Users size={18} /><span><strong>{emails.split(/[\n,;]+/).filter((email) => email.includes("@")).length} recipients</strong>Invites expire after 7 days. You can revoke them at any time.</span></div><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setInviteOpen(false)}>Cancel</button><button type="submit" className="button button-primary" disabled={!emails.includes("@")}><Mail size={16} />Send invitations</button></div></form></Modal>
  </div>;
}
