"use client";

import Link from "next/link";
import { ArrowRight, ArrowUpRight, CalendarDays, CheckCircle2, Clock3, Video } from "lucide-react";
import { schedule, weekActivity } from "@/lib/demo-data";
import { useDemo } from "@/components/providers/demo-provider";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/ui/progress";

export function SchedulePanel({ limit = 3 }: { limit?: number }) {
  const { courses, notify } = useDemo();
  return (
    <section className="panel schedule-panel">
      <div className="panel-heading"><div><p className="eyebrow">Your schedule</p><h2>Coming up</h2></div><Link href="/calendar" className="icon-link" aria-label="Open calendar"><ArrowUpRight size={18} /></Link></div>
      <div className="schedule-list">
        {schedule.slice(0, limit).map((event, index) => {
          const course = courses.find((item) => item.id === event.courseId);
          return (
            <div className="schedule-item" key={event.id}>
              <div className="schedule-date"><strong>{event.day}</strong><span>DEC</span></div>
              <div className="schedule-item-copy"><span className="schedule-type">{event.type}</span><h3>{event.title}</h3><p><Clock3 size={13} />{index === 0 ? "Today" : event.dateLabel} · {event.time}</p><small>{course?.code}</small></div>
              {event.meetingUrl && index === 0 && <button className="schedule-join" type="button" onClick={() => notify("Opening demo classroom", "This is a safe demo link; no external meeting is started.", "info")} aria-label={`Join ${event.title}`}><Video size={16} /></button>}
            </div>
          );
        })}
      </div>
      <Link href="/calendar" className="panel-footer-link">Open full calendar<ArrowRight size={15} /></Link>
    </section>
  );
}

export function WeeklyActivity() {
  const max = 75;
  const total = weekActivity.reduce((sum, day) => sum + day.minutes, 0);
  return (
    <section className="panel activity-panel">
      <div className="panel-heading"><div><p className="eyebrow">Your momentum</p><h2>Learning activity</h2></div><Badge tone="green">+18% this week</Badge></div>
      <div className="activity-summary"><strong>{Math.floor(total / 60)}h {total % 60}m</strong><span>of focused learning</span><span className="activity-target"><CheckCircle2 size={14} />12 lessons completed</span></div>
      <div className="week-chart" aria-label="Learning minutes from Monday to Sunday">
        {weekActivity.map((day, index) => <div className="week-chart-day" key={day.day}><div className="week-bar-track"><span className={index === 3 ? "week-bar peak" : "week-bar"} style={{ height: `${Math.max(day.minutes ? 12 : 3, (day.minutes / max) * 100)}%` }}>{day.minutes > 0 && <span className="week-bar-tooltip">{day.minutes} min</span>}</span></div><small>{day.day}</small></div>)}
      </div>
      <div className="weekly-goal"><span><CalendarDays size={16} />Weekly goal</span><strong>3h 48m / 6h</strong></div>
      <ProgressBar value={63} />
    </section>
  );
}

export function TeachingPulse() {
  return (
    <section className="panel teaching-pulse">
      <div className="panel-heading"><div><p className="eyebrow">Last 8 weeks</p><h2>Learner engagement</h2></div><select aria-label="Engagement period" defaultValue="8w"><option value="8w">8 weeks</option><option value="4w">4 weeks</option></select></div>
      <div className="engagement-kpis"><div><strong>82%</strong><span>Weekly active learners</span></div><div><strong>74%</strong><span>Avg. course completion</span></div><Badge tone="green">Healthy</Badge></div>
      <div className="line-chart" aria-label="Learner engagement trending upward">
        <div className="chart-y-labels"><span>100%</span><span>75%</span><span>50%</span><span>25%</span></div>
        <svg viewBox="0 0 640 180" preserveAspectRatio="none" role="img">
          <defs><linearGradient id="engagementFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#4d806c" stopOpacity=".22" /><stop offset="100%" stopColor="#4d806c" stopOpacity="0" /></linearGradient></defs>
          <path className="chart-grid-line" d="M0 20H640M0 70H640M0 120H640M0 170H640" />
          <path d="M0 135 C45 128 55 104 92 110 S150 126 183 102 S242 62 275 76 S330 112 366 85 S420 50 458 62 S520 84 548 52 S605 32 640 24 L640 180 L0 180Z" fill="url(#engagementFill)" />
          <path className="engagement-line" d="M0 135 C45 128 55 104 92 110 S150 126 183 102 S242 62 275 76 S330 112 366 85 S420 50 458 62 S520 84 548 52 S605 32 640 24" />
          <circle cx="640" cy="24" r="5" className="chart-last-dot" />
        </svg>
        <div className="chart-x-labels"><span>Oct 19</span><span>Oct 26</span><span>Nov 2</span><span>Nov 9</span><span>Nov 16</span><span>Nov 23</span><span>Nov 30</span><span>Dec 7</span></div>
      </div>
    </section>
  );
}
