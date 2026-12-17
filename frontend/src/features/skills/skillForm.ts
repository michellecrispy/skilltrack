import type { FieldErrors } from "../../app/api";
import { LEARNING_GOAL_MAX, LEVELS, SKILL_NAME_MAX } from "./constants";
import type { Level, Skill, SkillInput } from "./types";

/** Form state is kept as strings so partial input is preserved exactly as typed. */
export interface SkillFormValues {
  name: string;
  category: string;
  current_level: string;
  target_level: string;
  learning_goal: string;
  deadline: string;
  progress: string;
}

export const EMPTY_FORM: SkillFormValues = {
  name: "",
  category: "",
  current_level: "",
  target_level: "",
  learning_goal: "",
  deadline: "",
  progress: "0",
};

export function formFromSkill(skill: Skill): SkillFormValues {
  return {
    name: skill.name,
    category: skill.category,
    current_level: skill.current_level,
    target_level: skill.target_level,
    learning_goal: skill.learning_goal,
    deadline: skill.deadline ?? "",
    progress: String(skill.progress),
  };
}

const LEVEL_KEYS = new Set<string>(LEVELS.map((level) => level.key));
// Count Unicode characters (code points) like the backend does.
const length = (value: string) => [...value].length;

function isCalendarDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  return (
    date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  );
}

/** Mirrors the backend rules; the backend still validates everything. */
export function validateSkillForm(
  values: SkillFormValues,
  categoryKeys: Set<string>,
): { errors: FieldErrors; input?: SkillInput } {
  const errors: FieldErrors = {};
  const name = values.name.trim();
  const goal = values.learning_goal.trim();

  if (!name) errors.name = ["Enter a skill name."];
  else if (length(name) > SKILL_NAME_MAX)
    errors.name = [`Use at most ${SKILL_NAME_MAX} characters.`];
  if (!categoryKeys.has(values.category)) errors.category = ["Choose a category."];
  if (!LEVEL_KEYS.has(values.current_level)) errors.current_level = ["Choose your current level."];
  if (!LEVEL_KEYS.has(values.target_level)) errors.target_level = ["Choose a target level."];
  if (!goal) errors.learning_goal = ["Describe your learning goal."];
  else if (length(goal) > LEARNING_GOAL_MAX) {
    errors.learning_goal = [`Use at most ${LEARNING_GOAL_MAX} characters.`];
  }
  if (values.deadline && !isCalendarDate(values.deadline)) {
    errors.deadline = ["Enter a valid date or leave it empty."];
  }
  const progress = values.progress.trim();
  if (!/^\d{1,3}$/.test(progress) || Number(progress) > 100) {
    errors.progress = ["Enter a whole number from 0 to 100."];
  }

  if (Object.keys(errors).length) return { errors };
  return {
    errors,
    input: {
      name,
      category: values.category,
      current_level: values.current_level as Level,
      target_level: values.target_level as Level,
      learning_goal: goal,
      deadline: values.deadline || null,
      progress: Number(progress),
    },
  };
}
