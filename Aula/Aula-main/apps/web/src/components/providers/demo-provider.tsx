"use client";

import {
  Suspense,
  createContext,
  type ReactNode,
  use,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { browser } from "react-dom";
import {
  initialAIChatMessages,
  initialAIChatSessions,
  initialAIExamRequests,
  initialGeneratedExams,
  initialGeneratedQuestions,
  initialMaterials,
  initialModules,
  initialAssessments,
  initialCourses,
  initialGrades,
  initialMembers,
  workspaces,
} from "@/lib/demo-data";
import type {
  AIChatMessage,
  AIChatSession,
  AIExamRequest,
  AnswerMap,
  Assessment,
  Classroom,
  ClassroomMembership,
  ClassroomMember,
  Course,
  CourseModule,
  GeneratedExam,
  GeneratedQuestion,
  GradeRecord,
  Material,
  Member,
  Module,
  LessonType,
  Role,
  ToastMessage,
} from "@/lib/types";
import {
  listClassrooms as apiListClassrooms,
  listMyClassrooms as apiListMyClassrooms,
  createClassroom as apiCreateClassroom,
  updateClassroom as apiUpdateClassroom,
  deleteClassroom as apiDeleteClassroom,
  addClassroomMember as apiAddClassroomMember,
  removeClassroomMember as apiRemoveClassroomMember,
  bulkAddClassroomMembers as apiBulkAddClassroomMembers,
  listClassroomMembers as apiListClassroomMembers,
} from "@/lib/api/classrooms";
import { getCompletedCount, getLessonCount, initials, slugify } from "@/lib/utils";
import { ensureBackendSession, setBackendRole } from "@/lib/api/client";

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
  materials: Material[];
  modules: Module[];
  classrooms: Classroom[];
  classroomMembers: ClassroomMember[];
  classroomMembersTotal: number;
  aiExamRequests: AIExamRequest[];
  generatedExams: GeneratedExam[];
  generatedQuestions: GeneratedQuestion[];
  aiChatSessions: AIChatSession[];
  aiChatMessages: AIChatMessage[];
  theme: "light" | "dark";
  setTheme: (theme: "light" | "dark") => void;
  toggleTheme: () => void;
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
  uploadMaterial: (input: {
    courseId: string;
    moduleId: string | null;
    lessonId: string | null;
    title: string;
    description: string | null;
    materialType: "file" | "link" | "youtube" | "text";
    contentType: string | null;
    sizeBytes: number;
    storageKey: string | null;
    externalUrl: string | null;
  }) => Material;
  updateMaterial: (materialId: string, changes: Partial<Material>) => void;
  deleteMaterial: (materialId: string) => void;
  listClassrooms: () => Promise<Classroom[]>;
  createClassroom: (name: string) => Promise<Classroom | null>;
  updateClassroom: (classroomId: string, name: string) => Promise<Classroom | null>;
  deleteClassroom: (classroomId: string) => Promise<void>;
  addClassroomMember: (classroomId: string, userId: string) => Promise<ClassroomMember | null>;
  removeClassroomMember: (classroomId: string, userId: string) => Promise<void>;
  bulkAddClassroomMembers: (classroomId: string, userIds: string[]) => Promise<void>;
  listClassroomMembers: (classroomId: string, limit?: number, offset?: number, q?: string) => Promise<ClassroomMember[]>;
  generateAIExam: (input: { courseId: string; materialId: string | null; testPattern: string; numQuestions: number; totalMarks: number; difficulty: "easy" | "medium" | "hard" }) => AIExamRequest;
  approveAIExam: (requestId: string, approve: boolean) => void;
  createAIChatSession: (courseId: string, title: string) => AIChatSession;
  sendAIMessage: (sessionId: string, message: string) => { userMessage: AIChatMessage; assistantMessage: AIChatMessage };
  resetDemo: () => void;
};

const DemoContext = createContext<DemoContextValue | null>(null);
const STORAGE_KEY = "aula-demo-v1";
const ACTIVE_CONTEXT_KEY = "aula-demo-v1-active";

function nextId(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

// browser() suspends during prerendering and resolves only once React has
// hydrated in the browser. Reading localStorage from here guarantees the
// stored values are applied after hydration, never during it.
function StorageHydrator({ onReady }: { onReady: () => void }) {
  use(browser());
  useEffect(() => {
    onReady();
  }, [onReady]);
  return null;
}

function storageKey(workspaceId: string, role: Role) {
  return `${STORAGE_KEY}-${workspaceId}-${role}`;
}

// The active role/workspace is stored separately so a page reload does not
// fall back to the Student snapshot when the user is previewing Faculty.
function activeContext(): { role: Role; workspaceId: string } {
  try {
    const raw = window.localStorage.getItem(ACTIVE_CONTEXT_KEY);
    if (raw) {
      const data = JSON.parse(raw) as { role?: Role; workspaceId?: string };
      const validWorkspace = workspaces.some((w) => w.id === data.workspaceId);
      if (
        (data.role === "student" || data.role === "faculty" || data.role === "admin") &&
        typeof data.workspaceId === "string" &&
        validWorkspace
      ) {
        return { role: data.role, workspaceId: data.workspaceId };
      }
    }
  } catch {
    window.localStorage.removeItem(ACTIVE_CONTEXT_KEY);
  }
  return { role: "student", workspaceId: workspaces[0].id };
}

export function DemoProvider({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<Role>("student");
  const [workspaceId, setWorkspaceId] = useState(workspaces[0].id);
  const [courses, setCourses] = useState<Course[]>(initialCourses);
  const [assessments, setAssessments] = useState<Assessment[]>(initialAssessments);
  const [members, setMembers] = useState<Member[]>(initialMembers);
  const [grades, setGrades] = useState<GradeRecord[]>(initialGrades);
  const [answers, setAnswers] = useState<Record<string, AnswerMap>>({});
  const [materials, setMaterials] = useState<Material[]>(initialMaterials);
  const [modules, setModules] = useState<Module[]>(initialModules);
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [classroomMembers, setClassroomMembers] = useState<ClassroomMember[]>([]);
  const [classroomMembersTotal, setClassroomMembersTotal] = useState(0);
  const [aiExamRequests, setAIExamRequests] = useState<AIExamRequest[]>(initialAIExamRequests);
  const [generatedExams, setGeneratedExams] = useState<GeneratedExam[]>(initialGeneratedExams);
  const [generatedQuestions, setGeneratedQuestions] = useState<GeneratedQuestion[]>(initialGeneratedQuestions);
  const [aiChatSessions, setAIChatSessions] = useState<AIChatSession[]>(initialAIChatSessions);
  const [aiChatMessages, setAIChatMessages] = useState<AIChatMessage[]>(initialAIChatMessages);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [hydrated, setHydrated] = useState(false);

  // Set the request identity before child effects can call the API.
  setBackendRole(role);

  const applyStored = useCallback(() => {
    const context = activeContext();
    const key = storageKey(context.workspaceId, context.role);
    try {
      const stored = window.localStorage.getItem(key);
      if (stored) {
        const data = JSON.parse(stored);
        setRole(context.role);
        setWorkspaceId(context.workspaceId);
        if (data.courses) setCourses(data.courses);
        if (data.assessments) setAssessments(data.assessments);
        if (data.members) setMembers(data.members);
        if (data.grades) setGrades(data.grades);
        if (data.answers) setAnswers(data.answers);
        if (data.materials) setMaterials(data.materials);
        if (data.modules) setModules(data.modules);
        if (data.aiExamRequests) setAIExamRequests(data.aiExamRequests);
        if (data.generatedExams) setGeneratedExams(data.generatedExams);
        if (data.generatedQuestions) setGeneratedQuestions(data.generatedQuestions);
        if (data.aiChatSessions) setAIChatSessions(data.aiChatSessions);
        if (data.aiChatMessages) {
          // Older stored data predates per-session messages.
          setAIChatMessages(
            (data.aiChatMessages as AIChatMessage[]).map((message) => ({
              ...message,
              sessionId: message.sessionId ?? "ai-session-1",
            })),
          );
        }
        if (data.theme) setTheme(data.theme);
      }
    } catch {
      window.localStorage.removeItem(key);
    }
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(
      ACTIVE_CONTEXT_KEY,
      JSON.stringify({ role, workspaceId }),
    );
    window.localStorage.setItem(
      storageKey(workspaceId, role),
      JSON.stringify({
        role,
        workspaceId,
        courses,
        assessments,
        members,
        grades,
        answers,
        materials,
        modules,
        aiExamRequests,
        generatedExams,
        generatedQuestions,
        aiChatSessions,
        aiChatMessages,
        theme,
      }),
    );
  }, [
    role,
    workspaceId,
    courses,
    assessments,
    members,
    grades,
    answers,
    materials,
    aiExamRequests,
    generatedExams,
    generatedQuestions,
    aiChatSessions,
    aiChatMessages,
    theme,
    hydrated,
  ]);

  function dismissToast(id: number) {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }

  useEffect(() => {
    if (theme === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
  }, [theme]);

  // Keep the backend demo session in sync with the UI role.
  useEffect(() => {
    ensureBackendSession(role);
  }, [role]);

  function toggleTheme() {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  }

  function notify(title: string, description?: string, tone: ToastMessage["tone"] = "success") {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((current) => [{ id, title, description, tone }, ...current]);
    window.setTimeout(() => dismissToast(id), 8000);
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

  function uploadMaterial(input: {
    courseId: string;
    moduleId: string | null;
    lessonId: string | null;
    title: string;
    description: string | null;
    materialType: "file" | "link" | "youtube" | "text";
    contentType: string | null;
    sizeBytes: number;
    storageKey: string | null;
    externalUrl: string | null;
  }) {
    const material: Material = {
      ...input,
      id: `material-${Date.now()}`,
      uploadedBy: "current-user",
      status: "active",
      createdAt: new Date().toISOString(),
      updatedAt: null,
    };
    setMaterials((current) => [material, ...current]);
    notify("Material posted", `${input.title} is now available to enrolled learners.`);
    return material;
  }

  function updateMaterial(materialId: string, changes: Partial<Material>) {
    setMaterials((current) =>
      current.map((m) =>
        m.id === materialId ? { ...m, ...changes, updatedAt: new Date().toISOString() } : m,
      ),
    );
    notify("Material updated", "Changes have been saved.");
  }

  function deleteMaterial(materialId: string) {
    setMaterials((current) => current.filter((m) => m.id !== materialId));
    notify("Material deleted", "The material has been removed.");
  }

  async function listClassrooms(): Promise<Classroom[]> {
    try {
      // Students may only see their own memberships; the full list needs
      // member.read, which the demo student role does not have.
      const data = role === "student" ? await apiListMyClassrooms() : await apiListClassrooms();
      setClassrooms(data);
      return data;
    } catch (error) {
      notify("Failed to load classrooms", error instanceof Error ? error.message : "Unknown error", "error");
      return [];
    }
  }

  async function createClassroom(name: string): Promise<Classroom | null> {
    try {
      const classroom = await apiCreateClassroom({ name });
      setClassrooms((current) => [...current, classroom]);
      notify("Classroom created", `"${classroom.name}" has been created.`);
      return classroom;
    } catch (error) {
      notify("Failed to create classroom", error instanceof Error ? error.message : "Unknown error", "error");
      return null;
    }
  }

  async function updateClassroom(classroomId: string, name: string): Promise<Classroom | null> {
    try {
      const classroom = await apiUpdateClassroom(classroomId, { name });
      setClassrooms((current) => current.map((c) => (c.id === classroomId ? { ...c, name } : c)));
      notify("Classroom updated", `"${classroom.name}" has been updated.`);
      return classroom;
    } catch (error) {
      notify("Failed to update classroom", error instanceof Error ? error.message : "Unknown error", "error");
      return null;
    }
  }

  async function deleteClassroom(classroomId: string): Promise<void> {
    try {
      await apiDeleteClassroom(classroomId);
      setClassrooms((current) => current.filter((c) => c.id !== classroomId));
      notify("Classroom deleted", "The classroom has been removed.");
    } catch (error) {
      notify("Failed to delete classroom", error instanceof Error ? error.message : "Unknown error", "error");
    }
  }

  async function addClassroomMember(classroomId: string, userId: string): Promise<ClassroomMember | null> {
    try {
      const membership = await apiAddClassroomMember(classroomId, { user_id: userId });
      const member: ClassroomMember = {
        id: membership.id,
        user_id: membership.user_id,
        name: "",
        email: "",
        initials: "",
        role: membership.role,
        joined_at: membership.joined_at,
      };
      setClassroomMembers((current) => [...current, member]);
      notify("Member added", "Member has been added to the classroom.");
      return member;
    } catch (error) {
      notify("Failed to add member", error instanceof Error ? error.message : "Unknown error", "error");
      return null;
    }
  }

  async function removeClassroomMember(classroomId: string, userId: string): Promise<void> {
    try {
      await apiRemoveClassroomMember(classroomId, userId);
      setClassroomMembers((current) => current.filter((m) => m.user_id !== userId));
      notify("Member removed", "Member has been removed from the classroom.");
    } catch (error) {
      notify("Failed to remove member", error instanceof Error ? error.message : "Unknown error", "error");
    }
  }

  async function bulkAddClassroomMembers(classroomId: string, userIds: string[]): Promise<void> {
    try {
      const result = await apiBulkAddClassroomMembers(classroomId, { user_ids: userIds });
      const newMembers: ClassroomMember[] = result.items.map((m) => ({
        id: m.id,
        user_id: m.user_id,
        name: "",
        email: "",
        initials: "",
        role: m.role,
        joined_at: m.joined_at,
      }));
      setClassroomMembers((current) => [...current, ...newMembers]);
      notify("Members added", `${newMembers.length} member(s) added to the classroom.`);
    } catch (error) {
      notify("Failed to add members", error instanceof Error ? error.message : "Unknown error", "error");
    }
  }

  async function listClassroomMembers(
    classroomId: string,
    limit = 50,
    offset = 0,
    q?: string,
  ): Promise<ClassroomMember[]> {
    try {
      const result = await apiListClassroomMembers(classroomId, limit, offset, q);
      const members: ClassroomMember[] = result.items.map((m) => ({
        id: m.id,
        user_id: m.user_id,
        name: "",
        email: "",
        initials: "",
        role: m.role,
        joined_at: m.joined_at,
      }));
      setClassroomMembers(members);
      setClassroomMembersTotal(result.total);
      return members;
    } catch (error) {
      notify("Failed to load members", error instanceof Error ? error.message : "Unknown error", "error");
      return [];
    }
  }

  function generateAIExam(input: {
    courseId: string;
    materialId: string | null;
    testPattern: string;
    numQuestions: number;
    totalMarks: number;
    difficulty: "easy" | "medium" | "hard";
  }) {
    const request: AIExamRequest = {
      id: `ai-exam-req-${Date.now()}`,
      courseId: input.courseId,
      materialId: input.materialId,
      testPattern: input.testPattern,
      numQuestions: input.numQuestions,
      totalMarks: input.totalMarks,
      difficulty: input.difficulty,
      status: "draft",
      createdAt: new Date().toISOString(),
      approvedAt: null,
      approvedBy: null,
    };
    setAIExamRequests((current) => [request, ...current]);

    const pointsPerQuestion = Math.max(1, Math.floor(input.totalMarks / input.numQuestions));
    const questions: GeneratedQuestion[] = [];
    for (let i = 1; i <= input.numQuestions; i++) {
      questions.push({
        id: `ai-q-${Date.now()}-${i}`,
        type: input.testPattern as GeneratedQuestion["type"],
        position: i,
        points: pointsPerQuestion,
        body: {
          stem: `[AI Draft ${input.difficulty}] Sample question ${i} generated from the uploaded material.`,
          options: input.testPattern === "mcq"
            ? [
                { id: "option_a", "text": "Option A" },
                { id: "option_b", "text": "Option B" },
                { id: "option_c", "text": "Option C" },
                { id: "option_d", "text": "Option D" },
              ]
            : input.testPattern === "multi_select"
            ? [
                { id: "option_a", "text": "Statement A" },
                { id: "option_b", "text": "Statement B" },
                { id: "option_c", "text": "Statement C" },
              ]
            : undefined,
        },
        answerKey: input.testPattern === "mcq"
          ? { selected_option_id: "option_b" }
          : input.testPattern === "multi_select"
          ? { selected_option_ids: ["option_a", "option_c"] }
          : input.testPattern === "true_false"
          ? { value: i % 2 === 0 }
          : { value: "Sample expected answer" },
      });
    }
    setGeneratedQuestions((current) => [...current, ...questions]);

    const exam: GeneratedExam = {
      id: `ai-exam-${Date.now()}`,
      courseId: input.courseId,
      aiRequestId: request.id,
      title: `AI-generated ${input.testPattern} exam (${input.difficulty})`,
      description: "This exam was generated by the AI assistant from your uploaded material. Review and approve before publishing.",
      durationMin: input.numQuestions * 2,
      maxAttempts: 1,
      releasePolicy: "manual",
      status: "draft",
      createdAt: new Date().toISOString(),
      publishedAt: null,
      questionCount: input.numQuestions,
      totalPoints: input.totalMarks,
    };
    setGeneratedExams((current) => [exam, ...current]);

    notify("AI exam generated", "Draft created. Review the questions before approving for students.");
    return request;
  }

  function approveAIExam(requestId: string, approve: boolean) {
    setAIExamRequests((current) =>
      current.map((req) =>
        req.id === requestId
          ? {
              ...req,
              status: approve ? "approved" : "rejected",
              approvedAt: approve ? new Date().toISOString() : null,
            }
          : req,
      ),
    );
    if (approve) {
      setGeneratedExams((current) =>
        current.map((exam) =>
          exam.aiRequestId === requestId
            ? { ...exam, status: "published", publishedAt: new Date().toISOString() }
            : exam,
        ),
      );
      notify("Exam approved", "The AI-generated exam is now available to students.");
    } else {
      notify("Exam rejected", "The draft was not approved and will not be published.");
    }
  }

  function createAIChatSession(courseId: string, title: string) {
    const session: AIChatSession = {
      id: nextId("ai-session"),
      courseId,
      title,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };
    setAIChatSessions((current) => [session, ...current]);
    return session;
  }

  function sendAIMessage(sessionId: string, message: string) {
    const now = new Date().toISOString();
    const userMessage: AIChatMessage = {
      id: nextId("ai-msg"),
      sessionId,
      role: "user",
      content: message,
      createdAt: now,
    };
    setAIChatMessages((current) => [...current, userMessage]);

    let reply = "";
    const lower = message.toLowerCase();
    if (lower.includes("exam") || lower.includes("quiz") || lower.includes("test")) {
      reply = "I can help you prepare for exams! I can explain key concepts, suggest practice questions, and review important topics from your course material. What would you like to focus on?";
    } else if (lower.includes("hello") || lower.includes("hi") || lower.includes("hey")) {
      reply = "Hello! I'm your AI tutor for this course. Ask me anything about the lessons, assignments, or course material, and I'll do my best to help.";
    } else {
      reply = `That's a great question about: '${message}'. Based on the course material, here's what you should know: the key concepts are covered in your lessons. Would you like me to break this down further or suggest related topics to review?`;
    }

    const assistantMessage: AIChatMessage = {
      id: nextId("ai-msg"),
      sessionId,
      role: "assistant",
      content: reply,
      createdAt: now,
    };
    setAIChatMessages((current) => [...current, assistantMessage]);

    setAIChatSessions((current) =>
      current.map((s) =>
        s.id === sessionId ? { ...s, updatedAt: now } : s,
      ),
    );

    return { userMessage, assistantMessage };
  }

  function resetDemo() {
    setRole("student");
    setWorkspaceId(workspaces[0].id);
    setCourses(initialCourses);
    setAssessments(initialAssessments);
    setMembers(initialMembers);
    setGrades(initialGrades);
    setAnswers({});
    setMaterials(initialMaterials);
    setAIExamRequests(initialAIExamRequests);
    setGeneratedExams(initialGeneratedExams);
    setGeneratedQuestions(initialGeneratedQuestions);
    setAIChatSessions(initialAIChatSessions);
    setAIChatMessages(initialAIChatMessages);
    // Clear every role/workspace snapshot, not just the unsuffixed legacy key.
    Object.keys(window.localStorage)
      .filter((key) => key.startsWith(STORAGE_KEY))
      .forEach((key) => window.localStorage.removeItem(key));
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
    materials,
    modules,
    classrooms,
    classroomMembers,
    classroomMembersTotal,
    aiExamRequests,
    generatedExams,
    generatedQuestions,
    aiChatSessions,
    aiChatMessages,
    theme,
    setTheme,
    toggleTheme,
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
    uploadMaterial,
    updateMaterial,
    deleteMaterial,
    listClassrooms,
    createClassroom,
    updateClassroom,
    deleteClassroom,
    addClassroomMember,
    removeClassroomMember,
    bulkAddClassroomMembers,
    listClassroomMembers,
    generateAIExam,
    approveAIExam,
    createAIChatSession,
    sendAIMessage,
    resetDemo,
  // The provider intentionally exposes stable demo-domain actions alongside reactive state.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [
    role,
    workspaceId,
    courses,
    assessments,
    members,
    grades,
    answers,
    materials,
    modules,
    classrooms,
    classroomMembers,
    classroomMembersTotal,
    aiExamRequests,
    generatedExams,
    generatedQuestions,
    aiChatSessions,
    aiChatMessages,
    theme,
    setTheme,
    toggleTheme,
    toasts,
  ]);

  // Always render children. All state above is initialized from deterministic
  // seed data, so the server and the client's hydration render are identical.
  // A loading shell here would drop route segments from prerendering and break
  // instant navigation validation. Stored data is applied by StorageHydrator,
  // which resolves only after React has hydrated. `hydrated` guards persistence
  // so we never overwrite storage before it has been read.
  return (
    <DemoContext.Provider value={value}>
      <Suspense fallback={null}>
        <StorageHydrator onReady={applyStored} />
      </Suspense>
      {children}
    </DemoContext.Provider>
  );
}

export function useDemo() {
  const context = useContext(DemoContext);
  if (!context) throw new Error("useDemo must be used inside DemoProvider");
  return context;
}
