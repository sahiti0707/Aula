"use client";

import {
  createContext,
  type ReactNode,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  initialAssessments,
  initialCourses,
  initialGrades,
  initialMembers,
  workspaces,
} from "@/lib/demo-data";
import type {
  AnswerMap,
  Assessment,
  Course,
  CourseModule,
  GradeRecord,
  LessonType,
  Member,
  Role,
  ToastMessage,
} from "@/lib/types";
import { getCompletedCount, getLessonCount, initials, slugify } from "@/lib/utils";

type NewCourse = Pick<Course, "title" | "code" | "category" | "description">;

type DemoContextValue = {
  role: Role;
  setRole: (role: Role) => void;
  workspaceId: string;
  setWorkspaceId: (id: string) => void;
  workspace: (typeof workspaces)[number];
  courses: Course[];
  assessments: Assessment[];
  members: Member[];
  grades: GradeRecord[];
  answers: Record<string, AnswerMap>;
  toasts: ToastMessage[];
  notify: (title: string, description?: string, tone?: ToastMessage["tone"]) => void;
  dismissToast: (id: number) => void;
  markLessonComplete: (courseId: string, lessonId: string, completed?: boolean) => void;
  createCourse: (input: NewCourse) => Course;
  publishCourse: (courseId: string) => void;
  addModule: (courseId: string, title: string) => void;
  addLesson: (courseId: string, moduleId: string, input: { title: string; type: LessonType; duration: number }) => void;
  createAssessment: (input: { courseId: string; title: string; kind: Assessment["kind"]; duration: number; dueLabel: string }) => void;
  saveAnswer: (assessmentId: string, questionId: string, answer: string | string[]) => void;
  submitAssessment: (assessmentId: string) => { score: number; autoPoints: number; autoMax: number; hasManual: boolean };
  resetAttempt: (assessmentId: string) => void;
  inviteMembers: (emails: string[], role: Member["role"]) => number;
  updateMember: (id: string, changes: Partial<Member>) => void;
  gradeSubmission: (id: string, score: number, feedback?: string) => void;
  releaseGrades: (assessmentId: string) => void;
  resetDemo: () => void;
};

const DemoContext = createContext<DemoContextValue | null>(null);
const STORAGE_KEY = "aula-demo-v1";

function storageKey(workspaceId: string, role: Role) {
  return `${STORAGE_KEY}-${workspaceId}-${role}`;
}

export function DemoProvider({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<Role>("student");
  const [workspaceId, setWorkspaceId] = useState(workspaces[0].id);
  const [courses, setCourses] = useState<Course[]>(initialCourses);
  const [assessments, setAssessments] = useState<Assessment[]>(initialAssessments);
  const [members, setMembers] = useState<Member[]>(initialMembers);
  const [grades, setGrades] = useState<GradeRecord[]>(initialGrades);
  const [answers, setAnswers] = useState<Record<string, AnswerMap>>({});
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [hydrated, setHydrated] = useState(false);

  /* eslint-disable react-hooks/set-state-in-effect -- Hydrate the demo adapter once from browser storage. */
  useEffect(() => {
    try {
      const stored = window.localStorage.getItem(storageKey(workspaceId, role));
      if (stored) {
        const data = JSON.parse(stored);
        if (data.role) setRole(data.role);
        if (data.workspaceId) setWorkspaceId(data.workspaceId);
        if (data.courses) setCourses(data.courses);
        if (data.assessments) setAssessments(data.assessments);
        if (data.members) setMembers(data.members);
        if (data.grades) setGrades(data.grades);
        if (data.answers) setAnswers(data.answers);
      }
    } catch {
      window.localStorage.removeItem(storageKey(workspaceId, role));
    } finally {
      setHydrated(true);
    }
  }, [workspaceId, role]);
  /* eslint-enable react-hooks/set-state-in-effect */

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(
      storageKey(workspaceId, role),
      JSON.stringify({ role, workspaceId, courses, assessments, members, grades, answers }),
    );
  }, [role, workspaceId, courses, assessments, members, grades, answers, hydrated]);

  function dismissToast(id: number) {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }

  function notify(title: string, description?: string, tone: ToastMessage["tone"] = "success") {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((current) => [...current.slice(-2), { id, title, description, tone }]);
    window.setTimeout(() => dismissToast(id), 4500);
  }

  function markLessonComplete(courseId: string, lessonId: string, completed = true) {
    setCourses((current) =>
      current.map((course) => {
        if (course.id !== courseId) return course;
        const modules = course.modules.map((module) => ({
          ...module,
          lessons: module.lessons.map((lesson) =>
            lesson.id === lessonId ? { ...lesson, completed } : lesson,
          ),
        }));
        const updated = { ...course, modules };
        const progress = Math.round((getCompletedCount(updated) / getLessonCount(updated)) * 100);
        const nextLesson = modules.flatMap((module) => module.lessons).find((lesson) => !lesson.completed);
        return { ...updated, progress, nextLessonId: nextLesson?.id ?? lessonId };
      }),
    );
    notify(completed ? "Lesson completed" : "Lesson marked as incomplete", completed ? "Your course progress has been updated." : undefined);
  }

  function createCourse(input: NewCourse) {
    const id = `course-${slugify(input.title)}-${Date.now().toString().slice(-4)}`;
    const firstModule: CourseModule = { id: `${id}-module-1`, title: "Getting started", lessons: [] };
    const course: Course = {
      ...input,
      id,
      instructor: "Dr. Maya Kapoor",
      instructorRole: "Course instructor",
      instructorAvatar: "/images/maya.jpg",
      cover: input.category === "Computer Science" ? "/images/course-data.jpg" : input.category === "Business" ? "/images/course-business.jpg" : "/images/course-design.jpg",
      color: "#e8eee4",
      accent: "#315d4b",
      students: 0,
      status: "draft",
      progress: 0,
      modules: [firstModule],
      nextLessonId: "",
      updatedAt: "Just now",
    };
    setCourses((current) => [course, ...current]);
    notify("Course created", "Your draft is ready for modules and lessons.");
    return course;
  }

  function publishCourse(courseId: string) {
    setCourses((current) => current.map((course) => course.id === courseId ? { ...course, status: "published", updatedAt: "Just now" } : course));
    notify("Course published", "Enrolled learners can now access the course content.");
  }

  function addModule(courseId: string, title: string) {
    setCourses((current) => current.map((course) => course.id === courseId ? {
      ...course,
      modules: [...course.modules, { id: `${courseId}-module-${Date.now()}`, title, lessons: [] }],
      updatedAt: "Just now",
    } : course));
    notify("Module added", title);
  }

  function addLesson(courseId: string, moduleId: string, input: { title: string; type: LessonType; duration: number }) {
    const lessonId = `${courseId}-lesson-${Date.now()}`;
    setCourses((current) => current.map((course) => course.id === courseId ? {
      ...course,
      nextLessonId: course.nextLessonId || lessonId,
      modules: course.modules.map((module) => module.id === moduleId ? {
        ...module,
        lessons: [...module.lessons, { ...input, id: lessonId, completed: false, summary: "New lesson content is ready to edit." }],
      } : module),
      updatedAt: "Just now",
    } : course));
    notify("Lesson added", input.title);
  }

  function createAssessment(input: { courseId: string; title: string; kind: Assessment["kind"]; duration: number; dueLabel: string }) {
    const assessment: Assessment = {
      ...input,
      id: `assessment-${Date.now()}`,
      description: "Add instructions and attach approved questions before publishing this assessment.",
      dueISO: "2026-12-31T23:59:00+05:30",
      maxAttempts: 1,
      attemptsUsed: 0,
      totalPoints: 0,
      status: "scheduled",
      releasePolicy: "manual",
      questions: [],
    };
    setAssessments((current) => [assessment, ...current]);
    notify("Assessment created", "It is saved as a draft. Add questions before publishing.");
  }

  function saveAnswer(assessmentId: string, questionId: string, answer: string | string[]) {
    setAnswers((current) => ({
      ...current,
      [assessmentId]: { ...current[assessmentId], [questionId]: answer },
    }));
    setAssessments((current) => current.map((assessment) =>
      assessment.id === assessmentId && assessment.status !== "graded" && assessment.status !== "submitted"
        ? { ...assessment, status: "in_progress" }
        : assessment,
    ));
  }

  function submitAssessment(assessmentId: string) {
    const assessment = assessments.find((item) => item.id === assessmentId);
    if (!assessment) return { score: 0, autoPoints: 0, autoMax: 0, hasManual: false };
    const attemptAnswers = answers[assessmentId] ?? {};
    let autoPoints = 0;
    let autoMax = 0;
    let hasManual = false;

    assessment.questions.forEach((question) => {
      if (question.type === "short_answer" || question.type === "long_answer") {
        hasManual = true;
        return;
      }
      autoMax += question.points;
      const actual = attemptAnswers[question.id];
      const expected = question.correctAnswer;
      const correct = Array.isArray(expected)
        ? Array.isArray(actual) && [...actual].sort().join(",") === [...expected].sort().join(",")
        : actual === expected;
      if (correct) autoPoints += question.points;
    });

    const score = autoMax ? Math.round((autoPoints / autoMax) * 100) : 0;
    setAssessments((current) => current.map((item) => item.id === assessmentId ? {
      ...item,
      status: hasManual ? "review" : "graded",
      attemptsUsed: item.attemptsUsed + 1,
      score: hasManual ? undefined : score,
    } : item));
    notify("Assessment submitted", hasManual ? "Objective answers are scored. Written responses are awaiting faculty review." : "Your results are now available.");
    return { score, autoPoints, autoMax, hasManual };
  }

  function resetAttempt(assessmentId: string) {
    setAnswers((current) => ({ ...current, [assessmentId]: {} }));
    setAssessments((current) => current.map((item) => item.id === assessmentId ? { ...item, status: "not_started", score: undefined } : item));
  }

  function inviteMembers(emails: string[], memberRole: Member["role"]) {
    const newMembers = emails.filter(Boolean).map((email, index): Member => {
      const namePart = email.split("@")[0].replace(/[._-]/g, " ");
      const name = namePart.replace(/\b\w/g, (letter) => letter.toUpperCase()) || `Invited member ${index + 1}`;
      return {
        id: `member-${Date.now()}-${index}`,
        name,
        email,
        initials: initials(name),
        role: memberRole,
        status: "Invited",
        lastActive: "Invited just now",
        courses: 0,
        color: "#e5ece5",
      };
    });
    setMembers((current) => [...newMembers, ...current]);
    notify(newMembers.length === 1 ? "Invitation sent" : `${newMembers.length} invitations sent`, "Each invite includes the current workspace policy.");
    return newMembers.length;
  }

  function updateMember(id: string, changes: Partial<Member>) {
    setMembers((current) => current.map((member) => member.id === id ? { ...member, ...changes } : member));
    notify("Member updated", "Workspace permissions have been refreshed.");
  }

  function gradeSubmission(id: string, score: number, feedback?: string) {
    setGrades((current) => current.map((grade) => grade.id === id ? { ...grade, score, feedback, status: "Graded" } : grade));
    notify("Grade saved", "The student will see it when results are released.");
  }

  function releaseGrades(assessmentId: string) {
    setGrades((current) => current.map((grade) => grade.assessmentId === assessmentId && grade.status !== "Not submitted" ? { ...grade, status: "Graded", score: grade.score ?? 80 } : grade));
    notify("Results released", "Students can now view their scores and feedback.");
  }

  function resetDemo() {
    setRole("student");
    setWorkspaceId(workspaces[0].id);
    setCourses(initialCourses);
    setAssessments(initialAssessments);
    setMembers(initialMembers);
    setGrades(initialGrades);
    setAnswers({});
    window.localStorage.removeItem(STORAGE_KEY);
    notify("Demo reset", "All sample progress and changes have been restored.", "info");
  }

  const value = useMemo<DemoContextValue>(() => ({
    role,
    setRole,
    workspaceId,
    setWorkspaceId,
    workspace: workspaces.find((item) => item.id === workspaceId) ?? workspaces[0],
    courses,
    assessments,
    members,
    grades,
    answers,
    toasts,
    notify,
    dismissToast,
    markLessonComplete,
    createCourse,
    publishCourse,
    addModule,
    addLesson,
    createAssessment,
    saveAnswer,
    submitAssessment,
    resetAttempt,
    inviteMembers,
    updateMember,
    gradeSubmission,
    releaseGrades,
    resetDemo,
  // The provider intentionally exposes stable demo-domain actions alongside reactive state.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [role, workspaceId, courses, assessments, members, grades, answers, toasts]);

  return <DemoContext.Provider value={value}>{children}</DemoContext.Provider>;
}

export function useDemo() {
  const context = useContext(DemoContext);
  if (!context) throw new Error("useDemo must be used inside DemoProvider");
  return context;
}
