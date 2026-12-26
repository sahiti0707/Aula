"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Bot, MessageSquarePlus, Send, Sparkles, UserRound } from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { cn } from "@/lib/utils";

export default function AITutorPage() {
  const {
    role,
    courses,
    aiChatSessions,
    aiChatMessages,
    createAIChatSession,
    sendAIMessage,
  } = useDemo();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const canTutor = role === "student";

  // Derive the active session instead of storing it in state (avoids setState-in-effect).
  const selectedSession =
    aiChatSessions.find((session) => session.id === activeSessionId) ??
    aiChatSessions[0] ??
    null;

  // Messages belong to a session, so a new session always starts empty.
  const sessionMessages = selectedSession
    ? aiChatMessages.filter((entry) => entry.sessionId === selectedSession.id)
    : [];
  const sessionCourse = courses.find((course) => course.id === selectedSession?.courseId);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [selectedSession?.id, sessionMessages.length]);

  function startSession() {
    const course = courses.find((item) => item.id === "course-hci") ?? courses[0];
    const session = createAIChatSession(course?.id ?? "course-hci", "New tutoring session");
    setActiveSessionId(session.id);
    setMessage("");
  }

  function handleSend(event: FormEvent) {
    event.preventDefault();
    const text = message.trim();
    if (!text || !selectedSession) return;
    sendAIMessage(selectedSession.id, text);
    setMessage("");
    setActiveSessionId(selectedSession.id);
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
          <button type="button" className="button button-primary" onClick={startSession}>
            <MessageSquarePlus size={17} />
            New session
          </button>
        }
      />

      <div className="tutor-layout">
        <aside className="panel tutor-sessions">
          <div className="tutor-sessions-heading">
            <Sparkles size={16} />
            <span>Your sessions</span>
          </div>
          {aiChatSessions.length === 0 ? (
            <p className="tutor-no-sessions">No sessions yet. Start one to begin.</p>
          ) : (
            <div className="tutor-session-list">
              {aiChatSessions.map((session) => {
                const count = aiChatMessages.filter((entry) => entry.sessionId === session.id).length;
                return (
                  <button
                    key={session.id}
                    type="button"
                    onClick={() => setActiveSessionId(session.id)}
                    className={cn("tutor-session-button", session.id === selectedSession?.id && "active")}
                  >
                    <Bot size={16} />
                    <span className="tutor-session-copy">
                      <strong>{session.title}</strong>
                      <small>{count} {count === 1 ? "message" : "messages"}</small>
                    </span>
                  </button>
                );
              })}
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
            {sessionMessages.length === 0 ? (
              <div className="tutor-empty">
                <span className="tutor-empty-icon"><Sparkles size={26} /></span>
                <h3>Ask me anything</h3>
                <p>I can explain concepts, suggest practice questions, and help you prepare for exams.</p>
              </div>
            ) : (
              <>
                {sessionMessages.map((entry) => (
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
              disabled={!selectedSession}
            />
            <button
              type="submit"
              className="button button-primary"
              disabled={!message.trim() || !selectedSession}
            >
              <Send size={17} />
              Send
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
