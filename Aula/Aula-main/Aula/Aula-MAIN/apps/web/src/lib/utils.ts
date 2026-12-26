import clsx, { type ClassValue } from "clsx";
import type { Course } from "./types";

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

export function getLessonCount(course: Course) {
  return course.modules.reduce((total, module) => total + module.lessons.length, 0);
}

export function getCompletedCount(course: Course) {
  return course.modules.reduce(
    (total, module) => total + module.lessons.filter((lesson) => lesson.completed).length,
    0,
  );
}

export function getAllLessons(course: Course) {
  return course.modules.flatMap((module) => module.lessons);
}

// Deterministic UTC formatters: locale/timezone-aware Intl output differs
// between the server and the browser and causes hydration mismatches.
function utcParts(value: string | Date) {
  const date = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(date.getTime())) return null;
  return {
    year: date.getUTCFullYear(),
    month: date.getUTCMonth() + 1,
    day: date.getUTCDate(),
    hour: date.getUTCHours(),
    minute: date.getUTCMinutes(),
  };
}

const pad = (value: number) => String(value).padStart(2, "0");

export function formatDate(value: string | Date) {
  const parts = utcParts(value);
  return parts ? `${parts.month}/${parts.day}/${parts.year}` : "";
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatDateShort(value: string | Date) {
  const parts = utcParts(value);
  return parts ? `${MONTHS[parts.month - 1]} ${parts.day}` : "";
}

export function formatDateTime(value: string | Date) {
  const parts = utcParts(value);
  return parts ? `${formatDate(value)} ${pad(parts.hour)}:${pad(parts.minute)}` : "";
}

export function formatMoney(minor: number, currency = "INR") {
  const fixed = (minor / 100).toFixed(minor % 100 === 0 ? 0 : 2);
  const [whole, fraction] = fixed.split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  const symbol = currency === "INR" ? "₹" : currency === "USD" ? "$" : `${currency} `;
  return `${symbol}${grouped}${fraction ? `.${fraction}` : ""}`;
}

export function formatMinutes(minutes: number) {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const remaining = minutes % 60;
  return remaining ? `${hours}h ${remaining}m` : `${hours}h`;
}

export function initials(name: string) {
  return name
    .split(" ")
    .filter((part) => part.length > 0)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
}

export function slugify(value: string) {
  return value.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}
