export type Role = "student" | "faculty" | "admin";

export type Workspace = {
  id: string;
  name: string;
  shortName: string;
  type: "organization" | "solo";
  plan: string;
  color: string;
};

export type LessonType = "video" | "reading" | "file" | "material" | "quiz" | "link";

export type Lesson = {
  id: string;
  title: string;
  type: LessonType;
  duration: number;
  completed: boolean;
  summary: string;
  content?: string[];
};

export type CourseModule = {
  id: string;
  title: string;
  lessons: Lesson[];
};

export type Course = {
  id: string;
  title: string;
  code: string;
  description: string;
  category: string;
  instructor: string;
  instructorRole: string;
  instructorAvatar?: string;
  cover: string;
  color: string;
  accent: string;
  students: number;
  status: "published" | "draft" | "archived";
  progress: number;
  modules: CourseModule[];
  nextLessonId: string;
  updatedAt: string;
};

export type QuestionType =
  | "mcq"
  | "multi_select"
  | "true_false"
  | "short_answer"
  | "long_answer";

export type Question = {
  id: string;
  type: QuestionType;
  prompt: string;
  options?: { id: string; text: string }[];
  correctAnswer?: string | string[];
  points: number;
  hint?: string;
};

export type Assessment = {
  id: string;
  courseId: string;
  title: string;
  kind: "Quiz" | "Exam" | "Assignment";
  description: string;
  dueISO: string;
  dueLabel: string;
  duration: number;
  maxAttempts: number;
  attemptsUsed: number;
  totalPoints: number;
  status: "not_started" | "in_progress" | "submitted" | "graded" | "scheduled" | "review";
  score?: number;
  releasePolicy: "immediate" | "manual" | "after_close";
  questions: Question[];
};

export type Member = {
  id: string;
  name: string;
  email: string;
  initials: string;
  role: "Owner" | "Admin" | "Faculty" | "Student";
  status: "Active" | "Invited" | "Pending";
  lastActive: string;
  courses: number;
  color: string;
};

export type Module = {
  id: string;
  title: string;
  course_id: string;
};

export type ScheduleItem = {
  id: string;
  courseId: string;
  title: string;
  type: "Live class" | "Deadline" | "Office hours" | "Exam";
  day: number;
  dateLabel: string;
  time: string;
  endTime: string;
  meetingUrl?: string;
  attendees?: number;
};

export type GradeRecord = {
  id: string;
  studentId: string;
  assessmentId: string;
  score: number | null;
  status: "Graded" | "Needs review" | "Submitted" | "Not submitted";
  submittedAt: string;
  feedback?: string;
};

export type AnswerMap = Record<string, string | string[]>;

export type ToastMessage = {
  id: number;
  title: string;
  description?: string;
  tone?: "success" | "info" | "error";
};

export type Material = {
  id: string;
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
  uploadedBy: string;
  status: string;
  createdAt: string;
  updatedAt: string | null;
};

export type AIExamRequest = {
  id: string;
  courseId: string;
  materialId: string | null;
  testPattern: string;
  numQuestions: number;
  totalMarks: number;
  difficulty: "easy" | "medium" | "hard";
  status: "draft" | "approved" | "rejected";
  createdAt: string;
  approvedAt: string | null;
  approvedBy: string | null;
};

export type GeneratedExam = {
  id: string;
  courseId: string;
  aiRequestId: string;
  title: string;
  description: string | null;
  durationMin: number;
  maxAttempts: number;
  releasePolicy: string;
  status: "draft" | "published";
  createdAt: string;
  publishedAt: string | null;
  questionCount: number;
  totalPoints: number;
};

export type GeneratedQuestion = {
  id: string;
  type: string;
  position: number;
  points: number;
  body: Record<string, unknown>;
  answerKey: unknown;
};

export type AIChatSession = {
  id: string;
  courseId: string;
  title: string;
  createdAt: string;
  updatedAt: string;
};

export type AIChatMessage = {
  id: string;
  sessionId: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
};

export type Classroom = {
  id: string;
  workspace_id: string;
  name: string;
  created_by: string;
  created_at: string;
};

export type ClassroomMembership = {
  id: string;
  workspace_id: string;
  classroom_id: string;
  user_id: string;
  role: string;
  joined_at: string;
};

export type ClassroomMember = {
  id: string;
  user_id: string;
  name: string;
  email: string;
  initials: string;
  role: string;
  joined_at: string;
};

// R2 commerce, billing and certificates
export type CatalogModule = { id: string; title: string; lessonCount: number };

export type CatalogItem = {
  id: string;
  workspaceId: string;
  title: string;
  summary: string;
  slug: string;
  priceMinor: number;
  currency: string;
  instructor: string;
  lessonCount: number;
  level: string;
  category: string;
};

export type CatalogCourse = CatalogItem & {
  outcomes: string[];
  modules: CatalogModule[];
};

export type OrderPublic = {
  id: string;
  courseId: string;
  workspaceId: string;
  status: string;
  amountMinor: number;
  taxMinor: number;
  totalMinor: number;
  currency: string;
  createdAt: string;
  checkoutUrl: string;
  accessGranted?: boolean;
};

export type PlanPublic = {
  code: string;
  name: string;
  audience: string;
  description: string;
  monthlyMinor: number;
  annualMinor: number;
  currency: string;
  features: string[];
  limits: Record<string, number | string>;
};

export type InvoicePublic = {
  id: string;
  number: string;
  planCode: string;
  amountMinor: number;
  currency: string;
  status: string;
  issuedAt: string;
  period: string;
};

export type SubscriptionPublic = {
  planCode: string;
  planName: string;
  status: string;
  currentPeriodEnd: string;
  cancelAtPeriodEnd: boolean;
  pendingPlanCode: string | null;
  invoices: InvoicePublic[];
};

export type CertificatePublic = {
  id: string;
  courseId: string;
  learnerName: string;
  courseTitle: string;
  serial: string;
  verificationCode: string;
  issuedAt: string;
  revokedAt: string | null;
  verificationUrl: string;
};

export type CertificateVerification = {
  valid: boolean;
  serial: string;
  learnerName: string;
  courseTitle: string;
  workspaceName: string;
  issuedAt: string;
  revokedAt: string | null;
};
