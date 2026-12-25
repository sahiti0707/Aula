"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Bot, Loader2, MessageSquarePlus, Send, Sparkles, UserRound } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import {
  createTutorSession,
  listBackendCourses,
  listTutorMessages,
  listTutorSessions,
  sendTutorMessage,
  type TutorMessage,
  type TutorSession,
} from "@/lib/api/ai";
import { cn } from "@/lib/utils";

type BackendCourse = { id: string; title: string };

export default function AITutorPage() {
  const { role, workspaceId, notify } = useDemo();
  const [courses, setCourses] = useState<BackendCourse[]>([]);
  const [courseId, setCourseId] = useState<string>("");
  const [sessions, setSessions] = useState<TutorSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const canTutor = role === "student";
  const selectedSession =
    sessions.find((session) => session.id === activeSessionId) ?? sessions[0] ?? null;
  const selectedSessionId = selectedSession?.id ?? null;
  const visibleMessages = selectedSession ? messages : [];
  const sessionCourse = courses.find((course) => course.id === selectedSession?.courseId);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [selectedSessionId, visibleMessages.length]);

  useEffect(() => {
    if (!canTutor) return;
    let active = true;
    listBackendCourses(workspaceId)
      .then((items) => {
        if (!active) return;
        setCourses(items);
        setCourseId((current) => current || items[0]?.id || "");
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load courses.");
      });
    return () => {
      active = false;
    };
  }, [canTutor]);

  useEffect(() => {
    if (!canTutor || !courseId) return;
    let active = true;
    listTutorSessions(workspaceId, courseId)
      .then((items) => {
        if (!active) return;
        setSessions(items);
        setActiveSessionId((current) => current ?? items[0]?.id ?? null);
      })
      .catch(() => {
        /* surfaced when starting a session */
      });
    return () => {
      active = false;
    };
  }, [canTutor, courseId]);

  useEffect(() => {
    if (!selectedSessionId) return;
    let active = true;
    listTutorMessages(workspaceId, selectedSessionId)
      .then((items) => {
        if (active) setMessages(items);
      })
      .catch(() => {
        if (active) setMessages([]);
      });
    return () => {
      active = false;
    };
  }, [selectedSessionId]);

  async function startSession() {
    if (!courseId) return;
    setBusy(true);
    try {
      const session = await createTutorSession(workspaceId, courseId, "New tutoring session");
      setSessions((current) => [session, ...current]);
      setActiveSessionId(session.id);
      setMessage("");
    } catch (err) {
      notify("Could not start session", err instanceof Error ? err.message : "Unknown error");
    } finally {
      setBusy(false);
    }
  }

  async function handleSend(event: FormEvent) {
    event.preventDefault();
    const text = message.trim();
    if (!text || !selectedSession) return;
    setBusy(true);
    try {
      const created = await sendTutorMessage(workspaceId, selectedSession.id, selectedSession.courseId, text);
      setMessages((current) => [...current, ...created]);
      setMessage("");
    } catch (err) {
      notify("Message failed", err instanceof Error ? err.message : "Unknown error");
    } finally {
      setBusy(false);
    }
  }

  if (!canTutor) {
    return (
      <div className="space-y-6">
        <PageHeader
          eyebrow="AI tutor"
          title="AI tutor"
          description="Ask questions about your course material and get instant help."
        />
        <EmptyState
          icon={Bot}
          title="Students only"
          description="The AI tutor is available to enrolled students. Switch to the student role to access it."
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="AI tutor"
        title="AI tutor"
        description="Ask questions about your course material and get instant help."
        actions={
          <button type="button" className="button button-primary" onClick={startSession} disabled={busy || !courseId}>
            {busy ? <Loader2 size={17} className="animate-spin" /> : <MessageSquarePlus size={17} />}
            New session
          </button>
        }
      />

      {error && <div className="commerce-error">{error}</div>}

      <div className="tutor-layout">
        <aside className="panel tutor-sessions">
          <div className="tutor-sessions-heading">
            <Sparkles size={16} />
            <span>Your sessions</span>
          </div>
          {sessions.length === 0 ? (
            <p className="tutor-no-sessions">No sessions yet. Start one to begin.</p>
          ) : (
            <div className="tutor-session-list">
              {sessions.map((session) => (
                <button
                  key={session.id}
                  type="button"
                  onClick={() => setActiveSessionId(session.id)}
                  className={cn("tutor-session-button", session.id === selectedSession?.id && "active")}
                >
                  <Bot size={16} />
                  <span className="tutor-session-copy">
                    <strong>{session.title}</strong>
                    <small>{session.id === selectedSession?.id ? visibleMessages.length : ""}</small>
                  </span>
                </button>
              ))}
            </div>
          )}
        </aside>

        <section className="tutor-chat">
          <header className="tutor-chat-header">
            <span className="tutor-chat-avatar"><Bot size={19} /></span>
            <div>
              <h2>{selectedSession?.title ?? "AI tutor"}</h2>
              <p>{sessionCourse?.title ?? "Course material"} · Always available</p>
            </div>
          </header>

          <div className="tutor-messages">
            {visibleMessages.length === 0 ? (
              <div className="tutor-empty">
                <span className="tutor-empty-icon"><Sparkles size={26} /></span>
                <h3>Ask me anything</h3>
                <p>I can explain concepts, suggest practice questions, and help you prepare for exams.</p>
              </div>
            ) : (
              <>
                {visibleMessages.map((entry) => (
                  <article
                    key={entry.id}
                    className={cn("tutor-message", entry.role === "user" && "user")}
                  >
                    <span className="tutor-message-avatar">
                      {entry.role === "user" ? <UserRound size={15} /> : <Bot size={15} />}
                    </span>
                    <div className="tutor-message-body">
                      <div className="tutor-message-meta">
                        <strong>{entry.role === "user" ? "You" : "Aula tutor"}</strong>
                        <time>{entry.createdAt.slice(11, 16)}</time>
                      </div>
                      <div className="tutor-message-bubble">{entry.content}</div>
                    </div>
                  </article>
                ))}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          <form className="tutor-composer" onSubmit={handleSend}>
            <input
              type="text"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Ask your AI tutor…"
              className="tutor-input"
              disabled={!selectedSession || busy}
            />
            <button
              type="submit"
              className="button button-primary"
              disabled={!message.trim() || !selectedSession || busy}
            >
              {busy ? <Loader2 size={17} className="animate-spin" /> : <Send size={17} />}
              Send
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
