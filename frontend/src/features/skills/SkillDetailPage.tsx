import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { formatDate, formatTimestamp, levelLabel } from "./constants";
import { DeleteSkillDialog } from "./DeleteSkillDialog";
import { SkillNotFound } from "./NotFound";
import { ProgressBar } from "./ProgressBar";
import type { Skill } from "./types";
import { useCategories } from "./useCategories";
import { errorMessage, isNotFound, useSkillApi } from "./useSkillApi";

type Load =
  | { status: "loading" }
  | { status: "missing" }
  | { status: "error"; message: string }
  | { status: "ready"; skill: Skill };

export function SkillDetailPage() {
  const { skillId = "" } = useParams();
  const api = useSkillApi();
  const navigate = useNavigate();
  const { label } = useCategories();
  const notice = (useLocation().state as { notice?: string } | null)?.notice;
  const [load, setLoad] = useState<{ key: string; value: Load } | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [confirming, setConfirming] = useState(false);
  const deleteButton = useRef<HTMLButtonElement>(null);
  const restoreFocus = useRef(false);
  const key = `${skillId}:${attempt}`;

  // Return focus to Delete once the dialog has closed (and its element has gone).
  useEffect(() => {
    if (!confirming && restoreFocus.current) {
      restoreFocus.current = false;
      deleteButton.current?.focus();
    }
  }, [confirming]);

  useEffect(() => {
    let active = true;
    const key = `${skillId}:${attempt}`;
    api.get(skillId).then(
      (skill) => active && setLoad({ key, value: { status: "ready", skill } }),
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

  const { skill } = current;

  async function handleDelete() {
    try {
      await api.remove(skill.id);
    } catch (error) {
      if (isNotFound(error)) {
        setConfirming(false);
        setLoad({ key, value: { status: "missing" } });
        return;
      }
      throw new Error(errorMessage(error, "The skill could not be deleted. Please try again."), {
        cause: error,
      });
    }
    navigate("/skills", { replace: true, state: { notice: `“${skill.name}” was deleted.` } });
  }

  function closeDialog() {
    restoreFocus.current = true;
    setConfirming(false);
  }

  return (
    <article aria-labelledby="skill-title">
      <p>
        <Link to="/skills">← My Skills</Link>
      </p>
      {notice && (
        <p className="notice success" role="status">
          {notice}
        </p>
      )}
      <div className="page-header">
        <h1 id="skill-title" className="wrap">
          {skill.name}
        </h1>
        <div className="actions">
          <Link className="button secondary" to={`/skills/${skill.id}/edit`}>
            Edit
          </Link>
          <button
            ref={deleteButton}
            type="button"
            className="danger-outline"
            onClick={() => setConfirming(true)}
          >
            Delete
          </button>
        </div>
      </div>

      <section className="panel" aria-label="Skill details">
        <dl className="details">
          <dt>Category</dt>
          <dd>{label(skill.category)}</dd>
          <dt>Current level</dt>
          <dd>{levelLabel(skill.current_level)}</dd>
          <dt>Target level</dt>
          <dd>{levelLabel(skill.target_level)}</dd>
          <dt>Learning goal</dt>
          <dd className="wrap pre-line">{skill.learning_goal}</dd>
          <dt>Deadline</dt>
          <dd>{skill.deadline ? formatDate(skill.deadline) : "Not set"}</dd>
          <dt>Progress</dt>
          <dd>
            <ProgressBar value={skill.progress} />
          </dd>
          <dt>Created</dt>
          <dd>{formatTimestamp(skill.created_at)}</dd>
          <dt>Last updated</dt>
          <dd>{formatTimestamp(skill.updated_at)}</dd>
        </dl>
      </section>

      {confirming && (
        <DeleteSkillDialog skillName={skill.name} onConfirm={handleDelete} onClose={closeDialog} />
      )}
    </article>
  );
}
