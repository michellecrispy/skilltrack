# SkillTrack Frontend

React + TypeScript + Vite client for SkillTrack. Phase 5.1 added the Login and Register pages, a
protected-route guard, and sign-out. Phase 5.2 adds the signed-in layout (sidebar on desktop, menu
below 1024 px) and the skill pages: My Skills (`/skills`), Skill Detail (`/skills/:id`), Add Skill
(`/skills/new`), and Edit Skill (`/skills/:id/edit`), with a delete confirmation dialog.

Routes are defined in `src/app/router.tsx` with `createBrowserRouter`; a data router is needed for
`useBlocker`, which asks before leaving a skill form with unsaved changes.

## Setup

Requires Node.js 22 and npm. All commands run from the `frontend/` directory.

```bash
npm ci
cp .env.example .env        # PowerShell: Copy-Item .env.example .env (optional; defaults match)
npm run dev                 # http://localhost:5173
```

Start the backend too (see [backend/README.md](../backend/README.md)), on `http://127.0.0.1:8000`.

## Talking to the API

The client calls `/api/v1/...` on its own origin, and the Vite dev server proxies `/api` to the
backend (`VITE_API_PROXY_TARGET`). The browser therefore sees a single origin, so the
`SameSite=Lax`, `Path=/api/v1` session cookie works without cross-site cookies. The proxy keeps the
browser's `Origin` header, which the backend checks against `FRONTEND_ORIGIN`
(`http://localhost:5173` by default). For `npm run preview` (port 4173), add
`http://localhost:4173` to `FRONTEND_ORIGIN`.

The CSRF token from `/auth/login` and `/auth/me` is kept in memory only, never in `localStorage`,
and sent as `X-CSRF-Token` on state-changing requests.

## Checks

```bash
npm run typecheck
npm run lint            # ESLint
npm run format:check    # Prettier (npm run format to fix)
npm run build
npm audit
```

Prettier (100-character lines, otherwise defaults) formats TypeScript, CSS, JSON, HTML, and
Markdown in this folder. ESLint handles code-quality rules only.
