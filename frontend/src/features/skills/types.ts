export type Level = "beginner" | "intermediate" | "advanced" | "expert";

export interface Skill {
  id: string;
  name: string;
  category: string;
  current_level: Level;
  target_level: Level;
  learning_goal: string;
  /** `YYYY-MM-DD`, or null when no deadline is set. */
  deadline: string | null;
  progress: number;
  created_at: string;
  updated_at: string;
}

export interface SkillPage {
  items: Skill[];
  page: number;
  page_size: number;
  total: number;
}

export interface SkillInput {
  name: string;
  category: string;
  current_level: Level;
  target_level: Level;
  learning_goal: string;
  deadline: string | null;
  progress: number;
}

export interface Category {
  key: string;
  label: string;
}
