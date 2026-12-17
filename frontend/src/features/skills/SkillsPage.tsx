import { useEffect, useState } from "react";
import { Link, useLocation, useSearchParams } from "react-router-dom";
import { PAGE_SIZE } from "./constants";
import { ProgressBar } from "./ProgressBar";
import type { SkillPage } from "./types";
import { useCategories } from "./useCategories";
import { errorMessage, useSkillApi } from "./useSkillApi";

function pageFromParams(value: string | null): number {
  const page = Number(value);
  return Number.isInteger(page) && page >= 1 ? page : 1;
}

type Load = { status: "loading" } | { status: "error"; message: string } | SkillPageLoaded;
type SkillPageLoaded = { status: "ready"; data: SkillPage };

export function SkillsPage() {
  const api = useSkillApi();
  const { label } = useCategories();
  const notice = (useLocation().state as { notice?: string } | null)?.notice;
  const [params, setParams] = useSearchParams();
  const page = pageFromParams(params.get("page"));
  const [load, setLoad] = useState<Load>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [loadedKey, setLoadedKey] = useState("");
  const key = `${page}:${attempt}`;

  useEffect(() => {
    // A newer page or retry replaces this request; its late answer is ignored.
    let active = true;
    api.list(page).then(
      (data) => {
        if (!active) return;
        setLoad({ status: "ready", data });
        setLoadedKey(`${page}:${attempt}`);
      },
      (error: unknown) => {
        if (!active) return;
        setLoad({
          status: "error",
          message: errorMessage(error, "Your skills could not be loaded."),
        });
        setLoadedKey(`${page}:${attempt}`);
      },
    );
    return () => {
      active = false;
    };
  }, [api, page, attempt]);

  const goTo = (next: number) => setParams(next === 1 ? {} : { page: String(next) });
  const current: Load = loadedKey === key ? load : { status: "loading" };

  return (
    <section aria-labelledby="skills-title">
      <div className="page-header">
        <h1 id="skills-title">My Skills</h1>
        <Link className="button primary inline" to="/skills/new">
          + Add Skill
        </Link>
      </div>
      {notice && (
        <p className="notice success" role="status">
          {notice}
        </p>
      )}

      {current.status === "loading" && (
        <p role="status" className="muted">
          Loading skills…
        </p>
      )}
      {current.status === "error" && (
        <div className="notice error" role="alert">
          <p>{current.message}</p>
          <button type="button" className="secondary" onClick={() => setAttempt((n) => n + 1)}>
            Try again
          </button>
        </div>
      )}
      {current.status === "ready" && (
        <SkillList data={current.data} categoryLabel={label} onPage={goTo} />
      )}
    </section>
  );
}

interface SkillListProps {
  data: SkillPage;
  categoryLabel: (key: string) => string;
  onPage: (page: number) => void;
}

function SkillList({ data, categoryLabel, onPage }: SkillListProps) {
  const pages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));

  if (data.total === 0) {
    return (
      <div className="panel empty">
        <h2>No skills yet</h2>
        <p>Add the first skill you want to track.</p>
        <Link className="button primary inline" to="/skills/new">
          + Add Skill
        </Link>
      </div>
    );
  }
  if (data.items.length === 0) {
    return (
      <div className="panel empty">
        <h2>No skills on this page</h2>
        <p>This page is past the end of your list.</p>
        <button type="button" className="secondary" onClick={() => onPage(1)}>
          Go to page 1
        </button>
      </div>
    );
  }

  return (
    <>
      <table className="skill-table">
        <caption className="visually-hidden">Your skills</caption>
        <thead>
          <tr>
            <th scope="col">Skill</th>
            <th scope="col">Category</th>
            <th scope="col">Progress</th>
            <th scope="col">
              <span className="visually-hidden">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {data.items.map((skill) => (
            <tr key={skill.id}>
              <th scope="row" className="wrap">
                {skill.name}
              </th>
              <td>{categoryLabel(skill.category)}</td>
              <td>
                <ProgressBar value={skill.progress} />
              </td>
              <td>
                <Link to={`/skills/${skill.id}`} aria-label={`View ${skill.name}`}>
                  View
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <ul className="skill-cards">
        {data.items.map((skill) => (
          <li key={skill.id} className="panel">
            <h2 className="wrap">{skill.name}</h2>
            <p className="muted">{categoryLabel(skill.category)}</p>
            <ProgressBar value={skill.progress} />
            <Link to={`/skills/${skill.id}`} aria-label={`View ${skill.name}`}>
              View
            </Link>
          </li>
        ))}
      </ul>

      <nav className="pagination" aria-label="Pagination">
        <button
          type="button"
          className="secondary"
          disabled={data.page <= 1}
          onClick={() => onPage(data.page - 1)}
        >
          Previous
        </button>
        <p>
          Page {data.page} of {pages} · {data.total} {data.total === 1 ? "skill" : "skills"}
        </p>
        <button
          type="button"
          className="secondary"
          disabled={data.page >= pages}
          onClick={() => onPage(data.page + 1)}
        >
          Next
        </button>
      </nav>
    </>
  );
}
