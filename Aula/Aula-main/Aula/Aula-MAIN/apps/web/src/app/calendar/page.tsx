"use client";

import { type FormEvent, useMemo, useState } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Plus,
  Radio,
  Users,
  Video,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Badge } from "@/components/ui/badge";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { schedule } from "@/lib/demo-data";
import type { ScheduleItem } from "@/lib/types";
import { cn } from "@/lib/utils";

const monthNames = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

export default function CalendarPage() {
  const { role, courses, notify } = useDemo();
  const [monthOffset, setMonthOffset] = useState(0);
  const [selectedDay, setSelectedDay] = useState(11);
  const [view, setView] = useState("Month");
  const [events, setEvents] = useState<ScheduleItem[]>(schedule);
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [day, setDay] = useState(15);
  const [time, setTime] = useState("10:00");
  const [courseId, setCourseId] = useState(courses[0]?.id ?? "");
  const currentDate = new Date(2026, 11 + monthOffset, 1);
  const month = currentDate.getMonth();
  const year = currentDate.getFullYear();
  const cells = useMemo(() => {
    const first = new Date(year, month, 1);
    const leading = (first.getDay() + 6) % 7;
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const previousDays = new Date(year, month, 0).getDate();
    const result: { day: number; other: boolean; key: string }[] = [];
    for (let index = leading - 1; index >= 0; index--) result.push({ day: previousDays - index, other: true, key: `prev-${index}` });
    for (let date = 1; date <= daysInMonth; date++) result.push({ day: date, other: false, key: `current-${date}` });
    let next = 1;
    while (result.length < 42) result.push({ day: next++, other: true, key: `next-${next}` });
    return result;
  }, [year, month]);
  const selectedEvents = monthOffset === 0 ? events.filter((event) => event.day === selectedDay) : [];
  const upcoming = events.filter((event) => event.day >= 11).slice(0, 4);

  function exportCalendar() {
    const body = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Aula//Learning Calendar//EN", ...events.flatMap((event) => ["BEGIN:VEVENT", `UID:${event.id}@aula.demo`, `SUMMARY:${event.title}`, `DTSTART;VALUE=DATE:202612${String(event.day).padStart(2, "0")}`, "END:VEVENT"]), "END:VCALENDAR"].join("\r\n");
    const url = URL.createObjectURL(new Blob([body], { type: "text/calendar" }));
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = "aula-calendar.ics"; anchor.click(); URL.revokeObjectURL(url);
    notify("Calendar exported", "Import the .ics file into Google Calendar, Outlook, or Apple Calendar.");
  }

  function addEvent(event: FormEvent) {
    event.preventDefault();
    if (!title.trim()) return;
    const [hours, minutes] = time.split(":").map(Number);
    const date = new Date(2026, 11, day, hours, minutes);
    const formatted = date.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
    setEvents((current) => [...current, { id: `event-${Date.now()}`, title: title.trim(), courseId, day, dateLabel: `Dec ${day}`, time: formatted, endTime: "", type: "Live class", meetingUrl: "https://meet.google.com/aula-demo", attendees: 0 }]);
    setSelectedDay(day); setMonthOffset(0); setTitle(""); setCreateOpen(false);
    notify("Session scheduled", "Enrolled learners can now see it on their course calendar.");
  }

  return <div>
    <PageHeader eyebrow="Plan your learning" title="Calendar" description="Live sessions, deadlines, exams, and office hours—kept in one calm view." actions={<><button className="button button-secondary" type="button" onClick={exportCalendar}><ArrowDownToLine size={16} />Export calendar</button>{role !== "student" && <button className="button button-primary" type="button" onClick={() => setCreateOpen(true)}><Plus size={17} />Add session</button>}</>} />
    <div className="calendar-layout"><section className="calendar-panel"><div className="calendar-toolbar"><div><button className="icon-button" type="button" aria-label="Previous month" onClick={() => setMonthOffset(monthOffset - 1)}><ChevronLeft size={19} /></button><button className="icon-button" type="button" aria-label="Next month" onClick={() => setMonthOffset(monthOffset + 1)}><ChevronRight size={19} /></button><h2>{monthNames[month]} <span>{year}</span></h2></div><div><button type="button" className="button button-ghost button-sm" onClick={() => { setMonthOffset(0); setSelectedDay(11); }}>Today</button><span className="view-toggle"><button type="button" className={cn(view === "Month" && "active")} onClick={() => setView("Month")}>Month</button><button type="button" className={cn(view === "Week" && "active")} onClick={() => setView("Week")}>Week</button></span></div></div>
      {view === "Month" ? <div className="calendar-grid"><div className="calendar-weekdays">{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((weekday) => <span key={weekday}>{weekday}</span>)}</div><div className="calendar-days">{cells.map((cell) => { const dayEvents = !cell.other && monthOffset === 0 ? events.filter((event) => event.day === cell.day) : []; const today = !cell.other && monthOffset === 0 && cell.day === 11; const selected = !cell.other && monthOffset === 0 && cell.day === selectedDay; return <button type="button" key={cell.key} className={cn("calendar-day", cell.other && "other-month", today && "today", selected && "selected")} onClick={() => { if (!cell.other) { setSelectedDay(cell.day); if (monthOffset !== 0) notify("No demo events this month", "Return to December to see the sample schedule.", "info"); } }}><span className="calendar-day-number">{cell.day}</span><span className="calendar-day-events">{dayEvents.slice(0, 2).map((event) => <span key={event.id} className={`calendar-event calendar-event-${event.type.toLowerCase().replace(" ", "-")}`}><i />{event.title}</span>)}{dayEvents.length > 2 && <small>+{dayEvents.length - 2} more</small>}</span></button>; })}</div></div> : <div className="week-agenda">{Array.from({ length: 7 }, (_, index) => index + 7).map((date) => <section key={date}><div className={cn("week-agenda-date", date === 11 && "today")}><span>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][date - 7]}</span><strong>{date}</strong></div><div>{events.filter((event) => event.day === date).map((event) => <button type="button" key={event.id} onClick={() => setSelectedDay(event.day)}><span>{event.time}</span><strong>{event.title}</strong><Badge tone="green">{event.type}</Badge></button>)}{events.every((event) => event.day !== date) && <p>No sessions scheduled</p>}</div></section>)}</div>}
      <div className="calendar-legend"><span><i className="event-dot-live" />Live class</span><span><i className="event-dot-deadline" />Deadline</span><span><i className="event-dot-office" />Office hours</span><span><i className="event-dot-exam" />Exam</span></div>
    </section><aside className="calendar-side"><section className="panel selected-day-panel"><div className="panel-heading"><div><p className="eyebrow">{monthOffset === 0 ? "December 2026" : `${monthNames[month]} ${year}`}</p><h2>{monthOffset === 0 && selectedDay === 11 ? "Today" : `${monthNames[month].slice(0, 3)} ${selectedDay}`}</h2></div><Badge>{selectedEvents.length} events</Badge></div>{selectedEvents.length ? <div className="selected-day-events">{selectedEvents.map((event) => { const course = courses.find((item) => item.id === event.courseId); return <article key={event.id}><span className={`selected-event-line event-line-${event.type.toLowerCase().replace(" ", "-")}`} /><div className="selected-event-content"><Badge tone={event.type === "Deadline" ? "orange" : event.type === "Exam" ? "purple" : "green"}>{event.type}</Badge><h3>{event.title}</h3><p>{course?.title}</p><span><Clock3 size={14} />{event.time}{event.endTime && `–${event.endTime}`}</span>{event.attendees && <span><Users size={14} />{event.attendees} attending</span>}{event.meetingUrl ? <button type="button" className="button button-primary button-sm button-full" onClick={() => notify("Demo classroom", "The meeting link is protected by course access in the production service.", "info")}><Video size={15} />Join session</button> : <button type="button" className="button button-secondary button-sm button-full" onClick={() => notify("Reminder set", "We’ll notify you before this deadline.")}><CalendarDays size={15} />Add reminder</button>}</div></article>; })}</div> : <div className="calendar-empty-day"><CalendarDays size={27} /><strong>A clear day</strong><p>No sessions or deadlines. A good time to get ahead.</p></div>}</section><section className="panel upcoming-list-panel"><div className="panel-heading"><div><p className="eyebrow">Don’t miss</p><h2>Next up</h2></div></div>{upcoming.map((event) => <button type="button" key={event.id} onClick={() => { setSelectedDay(event.day); setMonthOffset(0); }}><span className="schedule-date"><strong>{event.day}</strong><small>DEC</small></span><span><strong>{event.title}</strong><small>{event.time} · {event.type}</small></span><ArrowRight size={14} /></button>)}</section></aside></div>
    <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Schedule a live session" description="Only learners with active course access will see the meeting link." size="sm"><form className="form-stack" onSubmit={addEvent}><label className="field"><span>Session title</span><input autoFocus required value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Module 3 design critique" /></label><label className="field"><span>Course</span><select value={courseId} onChange={(event) => setCourseId(event.target.value)}>{courses.map((course) => <option key={course.id} value={course.id}>{course.code} · {course.title}</option>)}</select></label><div className="form-row"><label className="field field-grow"><span>December day</span><input type="number" min={1} max={31} value={day} onChange={(event) => setDay(Number(event.target.value))} /></label><label className="field field-code"><span>Start time</span><input type="time" value={time} onChange={(event) => setTime(event.target.value)} /></label></div><div className="form-note"><span>Secure meeting links</span><p>HTTPS provider links are revealed only at the configured visibility time.</p></div><div className="modal-actions"><button type="button" className="button button-ghost" onClick={() => setCreateOpen(false)}>Cancel</button><button type="submit" className="button button-primary"><Radio size={16} />Schedule session</button></div></form></Modal>
  </div>;
}
