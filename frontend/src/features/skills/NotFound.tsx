import { Link } from "react-router-dom";

/** The same message for a missing skill and another user's skill: nothing is disclosed. */
export function SkillNotFound() {
  return (
    <section className="panel" aria-labelledby="not-found-title">
      <h1 id="not-found-title">Skill not found</h1>
      <p>This skill does not exist or is not available to your account.</p>
      <Link to="/skills">Back to My Skills</Link>
    </section>
  );
}
