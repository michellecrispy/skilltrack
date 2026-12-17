# Phase 5.1 — Registration and Authentication

**Status:** Completed on 2026-12-17. Implemented and verified in a Linux cloud environment; reviewed and merged by the project owner (PR #3).

## Scope

The first Phase 5 roadmap item, "Implement registration and authentication", end to end: database tables, API, and frontend pages. It also closes the five limitations carried over from [Phase 4.2](../phase-4/02-backend-development-foundation.md#known-limitations-carried-into-phase-5). Skill CRUD, categories, and the dashboard are later sub-phases.

| Area | Implementation |
| --- | --- |
| Domain tables | `backend/app/db/user.py` (`User`, `UserSession`), `backend/app/db/skill.py` (`Skill`), migration `0002_domain_tables` |
| UTC timestamps | `backend/app/db/types.py` (`UTCDateTime`): aware UTC values on SQLite and PostgreSQL; naive values are rejected |
| Passwords, tokens, CSRF | `backend/app/core/security.py` (Argon2id, SHA-256 token hash, HMAC-derived CSRF token, constant-time compare) |
| Auth endpoints | `backend/app/api/v1/auth.py`: `POST /register`, `POST /login`, `POST /logout`, `GET /me` under `/api/v1/auth` |
| Session, CSRF, origin dependencies | `backend/app/api/deps.py` (`Authenticated`, `AuthenticatedWrite`) |
| Account and session logic | `backend/app/services/auth.py` |
| Rate limits | `backend/app/core/rate_limit.py` (rolling window, thread-safe, per process) |
| Body size limit | `backend/app/core/body_limit.py` (ASGI middleware, 16 KiB, `413`) |
| Frontend | `frontend/src/app/api.ts`, `frontend/src/features/auth/*`, placeholder `frontend/src/features/dashboard/DashboardPage.tsx` |

### Phase 4 carry-overs

| Carry-over | Resolution |
| --- | --- |
| No domain tables | `users`, `user_sessions`, and `skills` follow the Phase 3.2 data model: unique `normalized_email` and `token_hash`, indexed `user_id`, composite `(user_id, category)` index, `ON DELETE CASCADE` from users, and check constraints for progress 0–100 and the four proficiency keys. The `skills` table exists now; its API is Phase 5.2. |
| 16 KiB body limit not enforced | `BodySizeLimitMiddleware` rejects bodies over `MAX_REQUEST_BODY_BYTES` (default 16,384) with the `payload_too_large` envelope, whether or not `Content-Length` is sent. It sits inside the CORS middleware so the browser can read the `413`. |
| `pip-audit` not a dev dependency | Added to `[project.optional-dependencies] dev`. |
| No Python lockfile | `backend/requirements-dev.txt` and `backend/requirements.txt`, generated with `uv pip compile --universal --generate-hashes` for Python 3.11+ on all platforms (Windows-only and non-Windows packages carry markers). Install with `pip install --require-hashes`. |
| No frontend formatter | Prettier 3.10.3 with `printWidth: 100`; `npm run format` and `npm run format:check`. The existing frontend files were reformatted once. |

### Design notes

- **Registration** trims the name (1–120 characters), validates and trims the email, and stores `normalized_email` in lower case. Passwords are 8–128 Unicode characters and are never trimmed. A duplicate normalized email returns `409`; the unique constraint also catches concurrent registrations. No session is created.
- **Login** returns the same `401` body for an unknown email and a wrong password, and verifies a dummy Argon2 hash for unknown emails so both paths take similar time. Login does not validate email syntax or password length, for the same reason. Every login issues a new token.
- **Sessions** store only the SHA-256 hash of a 256-bit random token. `expires_at` and `last_seen_at` move to now + 7 days on each successful authenticated request, and the cookie `Max-Age` is refreshed with them. Expired sessions are deleted when presented.
- **CSRF token** = HMAC-SHA256(`SESSION_SECRET`, session token hash). It is bound to one session, differs from the session token, is not stored, and is compared in constant time. `/auth/login` and `/auth/me` return it.
- **Order of checks for `POST /auth/logout`:** no live session gives `401` and clears the cookie; a live session with a bad or missing CSRF token or an untrusted `Origin` gives `403` and keeps the session.
- **Rate limits** follow API specification section 10: register 5 per IP, login 10 per IP, and 5 failed logins per normalized email (unknown emails included) per 15 minutes, with `429 rate_limited` and `Retry-After`. Blocked attempts are not counted. The store is in memory, which is enough for one process; a multi-worker deployment needs a shared store (Phase 6).
- **Frontend:** the Vite dev server proxies `/api` to the backend, so the session cookie is first-party. Login/Register follow the Phase 3.5 wireframes: labelled fields, a password visibility toggle, field errors linked with `aria-describedby`, generic sign-in errors, email kept and password cleared after a failed sign-in, Register redirecting to Login with a confirmation and no auto-login, guests sent to Login with a safe return path, and signed-in users sent from Login/Register to the Dashboard. The CSRF token lives in memory only. The Dashboard is a placeholder with sign-out until the dashboard sub-phase.

## Verification record

**Date:** 2026-12-17  
**Environment:** Linux cloud container (fresh clone of `main` at `858bd8b`), Python 3.13.18, Node.js 22.23.5, npm 10.9.9, Chromium through Playwright.  
**New packages:** argon2-cffi 25.1.0, email-validator 2.4.0, pip-audit 2.10.1, prettier 3.10.3.

| Check | Command | Result |
| --- | --- | --- |
| Automated tests | `python -m pytest` | 76 passed (auth 34, models 10, config 10, errors 8, database 5, body limit 4, migrations 4, health 1) |
| Lint and formatting | `ruff check .` and `ruff format --check .` | All checks passed; 38 files already formatted |
| Migrations | `alembic upgrade head`, `alembic downgrade base`, `alembic upgrade head`, `alembic check` | Round trip succeeded; `0002_domain_tables (head)`; no drift |
| Offline SQL | `alembic upgrade head --sql` | Generated; creates the three domain tables plus `alembic_version` |
| DB connectivity | `python -m app.db.check` | OK |
| Hashed lockfile install | Fresh venv: `pip install --require-hashes -r requirements-dev.txt`, `pip install --no-deps -e .`, `pip check` | Installed; no broken requirements; 76 tests passed in that venv |
| Python dependency audit | `pip-audit -r requirements-dev.txt --require-hashes --disable-pip` and `pip-audit --skip-editable` | No known vulnerabilities found |
| Frontend checks | `npm run typecheck`, `npm run lint`, `npm run format:check`, `npm run build` | All passed |
| npm audit | `npm audit` | Before: 1 critical (`cross-spawn`) and 1 low (`minimatch`), both dev-only through ESLint and already present on `main`. `npm audit fix` updated `package-lock.json` within the declared ranges; after: 0 vulnerabilities |
| End-to-end browser run | Backend (`uvicorn`, migrated SQLite) + `npm run dev`, driven with Playwright | See below |

### End-to-end browser run

| Step | Observed |
| --- | --- |
| Guest opens `/dashboard` | Redirected to `/login` |
| Submit empty Register form | Three field errors shown; inputs marked `aria-invalid` |
| Password visibility toggle | Input switches to `type="text"` |
| Register `Ayu` / `  Ayu@Example.com ` | Redirected to `/login` with "Account created. Sign in to continue."; email prefilled; no cookie set |
| Register the same email again (different case) | "An account with this email already exists." on the Email field |
| Sign in with a wrong password | "Email or password is incorrect."; email kept, password cleared |
| Sign in correctly | Redirected to `/dashboard`, "Welcome, Ayu" |
| Session cookie | `Path=/api/v1`, `HttpOnly`, `SameSite=Lax`, about 7 days; `localStorage` empty |
| Reload `/dashboard` | Still signed in (`/auth/me`) |
| Signed-in user opens `/login` | Redirected to `/dashboard` |
| 320 px wide viewport | No horizontal overflow |
| Sign out | Redirected to `/login`; session cookie removed |
| Guest opens `/dashboard?tab=x`, then signs in | Returned to `/dashboard?tab=x` |

### Not verified in this sub-phase

- Windows: the hashed lockfile install and the new tests have not been run on Windows yet. The lockfiles include Windows wheels and markers (for example `colorama` on Windows, `uvloop` elsewhere).
- Automated frontend tests: there is no frontend test runner yet. The browser run above was manual and is not committed. Frontend test tooling belongs to the roadmap item "Add automated unit and integration tests".
- Deployment concerns (shared rate-limit store, trusted proxy IPs, HTTPS cookies) are Phase 6.

## Completion criteria

| Criterion | Evidence | Met |
| --- | --- | --- |
| Accounts can be registered with validated, normalized input and hashed passwords | Registration tests; browser run | Yes |
| Login creates a server-side session in an HttpOnly cookie; generic failures | Login tests; cookie check in browser run | Yes |
| Logout revokes only the current session; CSRF and origin enforced | Logout and CSRF tests | Yes |
| Seven-day inactivity lifetime with refresh; expired sessions rejected | Session lifetime tests | Yes |
| Rate limits and body limit as specified | Rate-limit and body-limit tests | Yes |
| Frontend Login/Register/guarded routes follow the Phase 3.5 contract | Browser run | Yes |
| Phase 4 carry-overs closed | Table above | Yes |
