import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useBlocker, useNavigate, useParams } from "react-router-dom";
import { ApiRequestError, type FieldErrors } from "../../app/api";
import { FieldShell } from "../../components/FieldShell";
import { FormField } from "../../components/FormField";
import { LEARNING_GOAL_MAX, LEVELS, SKILL_NAME_MAX } from "./constants";
import { SkillNotFound } from "./NotFound";
import { EMPTY_FORM, formFromSkill, validateSkillForm, type SkillFormValues } from "./skillForm";
import type { Skill } from "./types";
import { useCategories } from "./useCategories";
import { errorMessage, isNotFound, useSkillApi } from "./useSkillApi";

type Load =
  | { status: "loading" }
  | { status: "missing" }
  | { status: "error"; message: string }
  | { status: "ready"; initial: SkillFormValues };

const DISCARD_MESSAGE = "Discard your unsaved changes?";

/** Create (`/skills/new`) and Edit (`/skills/:skillId/edit`) share this page. */
export function SkillFormPage() {
  const { skillId } = useParams();
  const api = useSkillApi();
  const [load, setLoad] = useState<{ key: string; value: Load } | null>(null);
  const [attempt, setAttempt] = useState(0);
  const key = `${skillId}:${attempt}`;

  useEffect(() => {
    if (!skillId) return;
    let active = true;
    const key = `${skillId}:${attempt}`;
    api.get(skillId).then(
      (skill: Skill) =>
        active && setLoad({ key, value: { status: "ready", initial: formFromSkill(skill) } }),
      (error: unknown) => {
        if (!active) return;
        const value: Load = isNotFound(error)
          ? { status: "missing" }
          : { status: "error", message: errorMessage(error, "This skill could not be loaded.") };
        setLoad({ key, value });
      },
    );
    return () => {
      active = false;
    };
  }, [api, skillId, attempt]);

  if (!skillId) return <SkillForm initial={EMPTY_FORM} />;

  const current: Load = load?.key === key ? load.value : { status: "loading" };
  if (current.status === "loading") {
    return (
      <p role="status" className="muted">
        Loading skill…
      </p>
    );
  }
  if (current.status === "missing") return <SkillNotFound />;
  if (current.status === "error") {
    return (
      <div className="notice error" role="alert">
        <p>{current.message}</p>
        <button type="button" className="secondary" onClick={() => setAttempt((n) => n + 1)}>
          Try again
        </button>
      </div>
    );
  }
  return <SkillForm key={skillId} skillId={skillId} initial={current.initial} />;
}

function SkillForm({ skillId, initial }: { skillId?: string; initial: SkillFormValues }) {
  const api = useSkillApi();
  const navigate = useNavigate();
  const { categories, failed: categoriesFailed, retry: retryCategories } = useCategories();
  const [values, setValues] = useState(initial);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [missing, setMissing] = useState(false);
  const saved = useRef(false);
  const formRef = useRef<HTMLFormElement>(null);
  const isEdit = Boolean(skillId);
  const backTo = isEdit ? `/skills/${skillId}` : "/skills";
  const dirty = (Object.keys(initial) as (keyof SkillFormValues)[]).some(
    (field) => values[field] !== initial[field],
  );

  // In-app navigation away from unsaved changes asks first; so does closing or reloading the tab.
  const blocker = useBlocker(() => dirty && !saved.current);
  useEffect(() => {
    if (blocker.state !== "blocked") return;
    if (window.confirm(DISCARD_MESSAGE)) blocker.proceed();
    else blocker.reset();
  }, [blocker]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  // Move focus to the first invalid field after a failed submit (not while the user types).
  const focusInvalid = useRef(false);
  useEffect(() => {
    if (focusInvalid.current) {
      focusInvalid.current = false;
      formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
    }
  }, [fieldErrors]);

  const set = (field: keyof SkillFormValues) => (value: string) => {
    setValues((previous) => ({ ...previous, [field]: value }));
    // An edited field's old error no longer applies; the next submit checks it again.
    setFieldErrors((previous) => {
      if (!previous[field]) return previous;
      const next = { ...previous };
      delete next[field];
      return next;
    });
  };

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setError(null);
    const keys = new Set(categories?.map((category) => category.key) ?? []);
    const { errors, input } = validateSkillForm(values, keys);
    focusInvalid.current = true;
    setFieldErrors(errors);
    if (!input) {
      setError("Please correct the highlighted fields.");
      return;
    }

    setSubmitting(true);
    try {
      const skill = skillId ? await api.update(skillId, input) : await api.create(input);
      saved.current = true;
      navigate(`/skills/${skill.id}`, {
        replace: !isEdit,
        state: { notice: isEdit ? "Changes saved." : "Skill created." },
      });
    } catch (caught) {
      setSubmitting(false);
      if (caught instanceof ApiRequestError && caught.status === 422) {
        focusInvalid.current = true;
        setFieldErrors(caught.fieldErrors);
        setError("Please correct the highlighted fields.");
      } else if (isEdit && caught instanceof ApiRequestError && caught.status === 404) {
        saved.current = true;
        setMissing(true);
      } else {
        setError(errorMessage(caught, "The skill could not be saved. Please try again."));
      }
    }
  }

  if (missing) return <SkillNotFound />;

  return (
    <section aria-labelledby="form-title" className="form-page">
      <p>
        <Link to={backTo}>← {isEdit ? "Back to skill" : "My Skills"}</Link>
      </p>
      <h1 id="form-title">{isEdit ? "Edit skill" : "Add a skill"}</h1>
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <form ref={formRef} className="panel" onSubmit={handleSubmit} noValidate>
        <FormField
          label="Skill name"
          required
          maxLength={SKILL_NAME_MAX}
          value={values.name}
          errors={fieldErrors.name}
          onChange={(event) => set("name")(event.target.value)}
        />

        <FieldShell
          label="Category"
          errors={fieldErrors.category}
          hint={categoriesFailed ? "Categories could not be loaded." : undefined}
        >
          {(control) => (
            <div className="inline-control">
              <select
                {...control}
                required
                value={values.category}
                disabled={!categories}
                onChange={(event) => set("category")(event.target.value)}
              >
                <option value="">{categories ? "Choose a category" : "Loading…"}</option>
                {categories?.map((category) => (
                  <option key={category.key} value={category.key}>
                    {category.label}
                  </option>
                ))}
              </select>
              {categoriesFailed && (
                <button type="button" className="link-button" onClick={retryCategories}>
                  Retry
                </button>
              )}
            </div>
          )}
        </FieldShell>

        <div className="field-row">
          {(["current_level", "target_level"] as const).map((field) => (
            <FieldShell
              key={field}
              label={field === "current_level" ? "Current level" : "Target level"}
              errors={fieldErrors[field]}
            >
              {(control) => (
                <select
                  {...control}
                  required
                  value={values[field]}
                  onChange={(event) => set(field)(event.target.value)}
                >
                  <option value="">Choose a level</option>
                  {LEVELS.map((level) => (
                    <option key={level.key} value={level.key}>
                      {level.label}
                    </option>
                  ))}
                </select>
              )}
            </FieldShell>
          ))}
        </div>

        <FieldShell
          label="Learning goal"
          errors={fieldErrors.learning_goal}
          hint={`What do you want to achieve? Up to ${LEARNING_GOAL_MAX} characters.`}
        >
          {(control) => (
            <textarea
              {...control}
              required
              rows={4}
              maxLength={LEARNING_GOAL_MAX}
              value={values.learning_goal}
              onChange={(event) => set("learning_goal")(event.target.value)}
            />
          )}
        </FieldShell>

        <div className="field-row">
          <FormField
            label="Deadline (optional)"
            type="date"
            value={values.deadline}
            errors={fieldErrors.deadline}
            hint="Leave empty for no deadline."
            onChange={(event) => set("deadline")(event.target.value)}
          />
          <FormField
            label="Progress (%)"
            type="number"
            inputMode="numeric"
            min={0}
            max={100}
            step={1}
            required
            value={values.progress}
            errors={fieldErrors.progress}
            hint="A whole number from 0 to 100."
            onChange={(event) => set("progress")(event.target.value)}
          />
        </div>

        <div className="actions">
          <Link className="button secondary" to={backTo}>
            Cancel
          </Link>
          <button type="submit" className="primary inline" disabled={submitting}>
            {submitting ? "Saving…" : isEdit ? "Save changes" : "Create skill"}
          </button>
        </div>
      </form>
    </section>
  );
}
