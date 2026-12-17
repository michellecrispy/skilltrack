import { useCallback, useEffect, useState } from "react";
import { loadCategories } from "./useSkillApi";
import type { Category } from "./types";

export function useCategories() {
  const [categories, setCategories] = useState<Category[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    loadCategories().then(
      (items) => {
        if (active) {
          setCategories(items);
          setFailed(false);
        }
      },
      () => {
        if (active) setFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [attempt]);

  const label = useCallback(
    (key: string) => categories?.find((item) => item.key === key)?.label ?? key,
    [categories],
  );
  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  return { categories, failed, retry, label };
}
