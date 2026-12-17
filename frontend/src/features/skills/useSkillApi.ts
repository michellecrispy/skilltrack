import { useMemo } from "react";
import { ApiRequestError, apiRequest } from "../../app/api";
import { useAuth } from "../auth/useAuth";
import { PAGE_SIZE } from "./constants";
import type { Category, Skill, SkillInput, SkillPage } from "./types";

type Method = "GET" | "POST" | "PATCH" | "DELETE";

/** Skill endpoints with the CSRF token attached; a 401 signs the user out locally. */
export function useSkillApi() {
  const { csrfToken, signOutLocally } = useAuth();

  return useMemo(() => {
    async function call<T>(path: string, method: Method = "GET", body?: unknown): Promise<T> {
      try {
        return await apiRequest<T>(path, { method, body, csrfToken });
      } catch (error) {
        // The session is gone: the route guard sends the user to Login and back here after.
        // Failed writes are never retried automatically.
        if (error instanceof ApiRequestError && error.status === 401) signOutLocally();
        throw error;
      }
    }
    const one = (id: string) => `/skills/${encodeURIComponent(id)}`;
    return {
      list: (page: number) => call<SkillPage>(`/skills?page=${page}&page_size=${PAGE_SIZE}`),
      get: (id: string) => call<Skill>(one(id)),
      create: (input: SkillInput) => call<Skill>("/skills", "POST", input),
      update: (id: string, input: Partial<SkillInput>) => call<Skill>(one(id), "PATCH", input),
      remove: (id: string) => call<void>(one(id), "DELETE"),
    };
  }, [csrfToken, signOutLocally]);
}

let categoriesRequest: Promise<Category[]> | null = null;

/** The fixed catalogue, fetched once per page load. A failed request can be retried. */
export function loadCategories(): Promise<Category[]> {
  categoriesRequest ??= apiRequest<{ items: Category[] }>("/categories").then(
    (response) => response.items,
    (error: unknown) => {
      categoriesRequest = null;
      throw error;
    },
  );
  return categoriesRequest;
}

/** 404 and a malformed id (422) both mean "no such skill for this user". */
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiRequestError && (error.status === 404 || error.status === 422);
}

export function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiRequestError) {
    if (error.status === 0) return error.message;
    if (error.status === 403) {
      return "The request was blocked by a security check. Reload the page and try again.";
    }
  }
  return fallback;
}
