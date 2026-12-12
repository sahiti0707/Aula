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
