"use client";

import { useEffect, useMemo, useState } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Plus,
  Radio,
  Video,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { Badge } from "@/components/ui/badge";
import { Modal } from "@/components/ui/modal";
import { PageHeader } from "@/components/ui/page-header";
import { listUpcomingSessions } from "@/lib/api/courses";
import type { LiveSessionPublic } from "@/lib/api/courses";
import { cn } from "@/lib/utils";

const monthNames = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

function getCalendarCells(year: number, month: number) {
  const first = new Date(year, month, 1);
  const leading = (first.getDay() + 6) % 7;
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const previousDays = new Date(year, month, 0).getDate();
  const cells: { day: number; other: boolean; key: string }[] = [];
  for (let index = leading - 1; index >= 0; index--) cells.push({ day: previousDays - index, other: true, key: `prev-${index}` });
  for (let date = 1; date <= daysInMonth; date++) cells.push({ day: date, other: false, key: `current-${date}` });
  let next = 1;
  while (cells.length < 42) cells.push({ day: next++, other: true, key: `next-${next}` });
  return cells;
}

export default function CalendarPage() {
  const { role, workspaceId, courses, notify } = useDemo();
  const [monthOffset, setMonthOffset] = useState(0);
  const [selectedDay, setSelectedDay] = useState(11);
  const [view, setView] = useState("Month");
  const [sessions, setSessions] = useState<LiveSessionPublic[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [day, setDay] = useState(15);
  const [time, setTime] = useState("10:00");
  const [courseId, setCourseId] = useState(courses[0]?.id ?? "");
  const [loading, setLoading] = useState(false);
  const currentDate = new Date(2026, 11 + monthOffset, 1);
  const month = currentDate.getMonth();
  const year = currentDate.getFullYear();

  const loadSessions = async () => {
    if (!courseId) return;
    setLoading(true);
    try {
      const data = await listUpcomingSessions(workspaceId, courseId);
      setSessions(data);
    } catch (err) {
      console.error("Failed to load sessions:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    (async () => {
      await loadSessions();
    })();
  }, [courseId]);

  const calendarEvents = monthOffset === 0 ? sessions : [];

  function exportCalendar() {
    const body = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Aula//Learning Calendar//EN", ...sessions.flatMap((event) => ["BEGIN:VEVENT", `UID:${event.id}@aula.demo`, `SUMMARY:${event.title}`, `DTSTART;VALUE=DATE:${new Date(event.startsAt).toISOString().slice(0, 10).replace(/-/g, "")}`, "END:VEVENT"]), "END:VCALENDAR"].join("\r\n");
    const url = URL.createObjectURL(new Blob([body], { type: "text/calendar" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "aula-calendar.ics";
    anchor.click();
    URL.revokeObjectURL(url);
    notify("Calendar exported", "Import the .ics file into Google Calendar, Outlook, or Apple Calendar.");
  }

  function addEvent(event: React.FormEvent) {
    event.preventDefault();
    if (!title.trim()) return;
    const [hours, minutes] = time.split(":").map(Number);
    const date = new Date(2026, 11, day, hours, minutes);
    const formatted = date.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
    setSelectedDay(day);
    setMonthOffset(0);
    setTitle("");
    setCreateOpen(false);
    notify("Session scheduled", "Live session links are managed by faculty in the course settings.", "info");
  }

  return (
    <div>
      <PageHeader
        eyebrow="Plan your learning"
        title="Calendar"
        description="Live sessions, deadlines, exams, and office hours—kept in one calm view."
        actions={
          <>
            <button className="button button-secondary" type="button" onClick={exportCalendar}>
              <ArrowDownToLine size={16} /> Export calendar
            </button>
            {role !== "student" && (
              <button className="button button-primary" type="button" onClick={() => setCreateOpen(true)}>
                <Plus size={17} /> Add session
              </button>
            )}
          </>
        }
      />
      <div className="calendar-layout">
        <section className="calendar-panel">
          <div className="calendar-toolbar">
            <div>
              <button
                type="button"
                className="icon-button"
                aria-label="Previous month"
                onClick={() => setMonthOffset(monthOffset - 1)}
              >
                <ChevronLeft size={19} />
              </button>
              <button
                type="button"
                className="icon-button"
                aria-label="Next month"
                onClick={() => setMonthOffset(monthOffset + 1)}
              >
                <ChevronRight size={19} />
              </button>
              <h2>
                {monthNames[month]} <span>{year}</span>
              </h2>
            </div>
            <div>
              <button type="button" className="button button-ghost button-sm" onClick={() => { setMonthOffset(0); setSelectedDay(11); }}>
                Today
              </button>
              <span className="view-toggle">
                <button type="button" className={cn(view === "Month" && "active")} onClick={() => setView("Month")}>
                  Month
                </button>
                <button type="button" className={cn(view === "Week" && "active")} onClick={() => setView("Week")}>
                  Week
                </button>
              </span>
            </div>
          </div>
          {view === "Month" ? (
            <div className="calendar-grid">
              <div className="calendar-weekdays">{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((weekday) => <span key={weekday}>{weekday}</span>)}</div>
              <div className="calendar-days">
                {getCalendarCells(year, month).map((cell) => {
                  const dayEvents = !cell.other && monthOffset === 0 ? sessions.filter((event) => new Date(event.startsAt).getDate() === cell.day) : [];
                  const today = !cell.other && monthOffset === 0 && cell.day === 11;
                  const selected = !cell.other && monthOffset === 0 && cell.day === selectedDay;
                  return (
                    <button
                      type="button"
                      key={cell.key}
                      className={cn("calendar-day", cell.other && "other-month", today && "today", selected && "selected")}
                      onClick={() => {
                        if (!cell.other) {
                          setSelectedDay(cell.day);
                          if (monthOffset !== 0) notify("No demo events this month", "Return to December to see the sample schedule.", "info");
                        }
                      }}
                    >
                      <span className="calendar-day-number">{cell.day}</span>
                      <span className="calendar-day-events">
                        {dayEvents.slice(0, 2).map((event) => (
                          <span key={event.id} className={`calendar-event calendar-event-${event.provider.toLowerCase()}`}>
                            <i />{event.title}
                          </span>
                        ))}
                        {dayEvents.length > 2 && <small>+{dayEvents.length - 2} more</small>}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="week-agenda">
              {[7, 8, 9, 10, 11, 12, 13].map((date) => (
                <section key={date}>
                  <div className={cn("week-agenda-date", date === 11 && "today")}>
                    <span>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][date - 7]}</span>
                    <strong>{date}</strong>
                  </div>
                  <div>
                    {sessions.filter((event) => new Date(event.startsAt).getDate() === date).map((event) => (
                      <button type="button" key={event.id} onClick={() => setSelectedDay(new Date(event.startsAt).getDate())}>
                        <span>{new Date(event.startsAt).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" })}</span>
                        <strong>{event.title}</strong>
                        <Badge tone="green">{event.provider}</Badge>
                      </button>
                    ))}
                    {sessions.every((event) => new Date(event.startsAt).getDate() !== date) && <p>No sessions scheduled</p>}
                  </div>
                </section>
              ))}
            </div>
          )}
        </section>
        <aside className="calendar-side">
          <section className="panel selected-day-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">{monthOffset === 0 ? "December 2026" : `${monthNames[month]} ${year}`}</p>
                <h2>{monthOffset === 0 && selectedDay === 11 ? "Today" : `${monthNames[month].slice(0, 3)} ${selectedDay}`}</h2>
              </div>
              <Badge>{calendarEvents.filter((event) => new Date(event.startsAt).getDate() === selectedDay).length} events</Badge>
            </div>
            {calendarEvents.filter((event) => new Date(event.startsAt).getDate() === selectedDay).length ? (
              <div className="selected-day-events">
                {calendarEvents.filter((event) => new Date(event.startsAt).getDate() === selectedDay).map((event) => (
                  <article key={event.id}>
                    <span className={`selected-event-line event-line-${event.provider.toLowerCase()}`} />
                    <div className="selected-event-content">
                      <Badge tone={event.provider === "zoom" ? "purple" : event.provider === "meet" ? "blue" : "green"}>
                        {event.provider}
                      </Badge>
                      <h3>{event.title}</h3>
                      <span>
                        <Clock3 size={14} />{" "}
                        {new Date(event.startsAt).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" })}
                      </span>
                      {event.joinUrl ? (
                        <button type="button" className="button button-primary button-sm button-full" onClick={() => notify("Demo classroom", "The meeting link is protected by course access in the production service.", "info")}>
                          <Video size={15} /> Join session
                        </button>
                      ) : (
                        <button type="button" className="button button-secondary button-sm button-full" onClick={() => notify("Reminder set", "We’ll notify you before this deadline.")}>
                          <CalendarDays size={15} /> Add reminder
                        </button>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <div className="calendar-empty-day">
                <CalendarDays size={27} />
                <strong>A clear day</strong>
                <p>No sessions or deadlines. A good time to get ahead.</p>
              </div>
            )}
          </section>
          <section className="panel upcoming-list-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Don’t miss</p>
                <h2>Next up</h2>
              </div>
            </div>
            {sessions.slice(0, 4).map((event) => (
              <button
                type="button"
                key={event.id}
                onClick={() => {
                  setSelectedDay(new Date(event.startsAt).getDate());
                  setMonthOffset(0);
                }}
              >
                <span className={`event-icon event-line-${event.provider.toLowerCase()}`} />
                <div className="event-content">
                  <Badge tone={event.provider === "zoom" ? "purple" : event.provider === "meet" ? "blue" : "green"}>{event.provider}</Badge>
                  <h3>{event.title}</h3>
                  <span>
                    <Clock3 size={14} />{" "}
                    {new Date(event.startsAt).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" })}
                  </span>
                </div>
              </button>
            ))}
          </section>
        </aside>
      </div>
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Schedule a live session"
        description="Only learners with active course access will see the meeting link."
        size="sm"
      >
        <form className="form-stack" onSubmit={addEvent}>
          <label className="field">
            <span>Session title</span>
            <input autoFocus required value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Module 3 design critique" />
          </label>
          <label className="field">
            <span>Course</span>
            <select value={courseId} onChange={(event) => setCourseId(event.target.value)}>
              {courses.map((course) => (
                <option key={course.id} value={course.id}>
                  {course.code} · {course.title}
                </option>
              ))}
            </select>
          </label>
          <div className="form-row">
            <label className="field field-grow">
              <span>December day</span>
              <input type="number" min={1} max={31} value={day} onChange={(event) => setDay(Number(event.target.value))} />
            </label>
            <label className="field field-code">
              <span>Start time</span>
              <input type="time" value={time} onChange={(event) => setTime(event.target.value)} />
            </label>
          </div>
          <div className="form-note">
            <span>Secure meeting links</span>
            <p>HTTPS provider links are revealed only at the configured visibility time.</p>
          </div>
          <div className="modal-actions">
            <button type="button" className="button button-ghost" onClick={() => setCreateOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="button button-primary">
              <Radio size={16} /> Schedule session
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
