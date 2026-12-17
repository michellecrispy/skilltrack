import type { Level } from "./types";

export const SKILL_NAME_MAX = 120;
export const LEARNING_GOAL_MAX = 2000;
export const PAGE_SIZE = 20;

export const LEVELS: { key: Level; label: string }[] = [
  { key: "beginner", label: "Beginner" },
  { key: "intermediate", label: "Intermediate" },
  { key: "advanced", label: "Advanced" },
  { key: "expert", label: "Expert" },
];

export function levelLabel(level: string): string {
  return LEVELS.find((item) => item.key === level)?.label ?? level;
}

/** A calendar date such as 2027-02-01, shown without any time-zone shift. */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString(undefined, {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function formatTimestamp(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
