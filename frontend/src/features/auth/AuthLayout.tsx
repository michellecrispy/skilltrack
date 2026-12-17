import type { ReactNode } from "react";

export function AuthLayout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="shell">
      <section className="card auth-card" aria-labelledby="auth-title">
        <p className="eyebrow">🌱 SkillTrack</p>
        <h1 id="auth-title">{title}</h1>
        {children}
      </section>
    </main>
  );
}
