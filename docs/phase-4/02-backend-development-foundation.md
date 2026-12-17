# Phase 4.2 — Backend and Development Foundation

**Status:** Completed on 2026-12-15. Verified in a clean Linux environment, reviewed and merged by the project owner (PR #1). Windows verification followed on 2026-12-17 (PR #2).

## Scope

Infrastructure only. No domain models, authentication, or business endpoints (those belong to Phase 5).

| Task | Implementation |
| --- | --- |
| Centralized settings | `backend/app/core/config.py` (`Settings`, cached `get_settings()`) |
| Environment variables | `APP_ENV`, `DATABASE_URL`, `DATABASE_ECHO`, `FRONTEND_ORIGIN`, `SESSION_SECRET`, `SESSION_COOKIE_SECURE`, documented in `backend/.env.example` |
| Database connection and sessions | `backend/app/db/session.py` (`create_db_engine`, `get_db`, `check_database_connection`); CLI `python -m app.db.check` |
| SQLAlchemy and Alembic | `backend/app/db/base.py` (declarative base with naming convention), `backend/alembic.ini`, `backend/alembic/env.py`, baseline revision `0001_baseline` |
| Baseline API error handling | `backend/app/core/errors.py` (`ApiError`, envelope handlers for HTTP, validation and unexpected errors) |
| Code formatting conventions | Ruff format and lint rules in `backend/pyproject.toml`, root `.editorconfig`, Ruff post-write hook for new migrations |
| Reproducible setup | [`backend/README.md`](../../backend/README.md) |

### Design notes

- Settings follow the architecture rule that configuration and secrets live outside source control. Production start-up fails fast on the example secret, a secret shorter than 32 characters, or `SESSION_COOKIE_SECURE=false`. Validation errors hide input so a secret never reaches logs.
- `FRONTEND_ORIGIN` feeds an explicit credentialed CORS allowlist; wildcard origins are rejected, as required by DEC-008 and the API specification. CSRF and origin validation for writes remain Phase 5 work.
- SQLite connections enforce foreign keys. Alembic uses batch mode on SQLite, and constraint names are deterministic, to keep the PostgreSQL path from DEC-003 open.
- Error codes match the API specification (`validation_error`, `unauthorized`, `forbidden`, `not_found`, `conflict`, `rate_limited`, `payload_too_large`) plus `bad_request`, `method_not_allowed`, and `internal_error`. Unexpected errors are logged server-side and returned without internals.
- The baseline migration is intentionally empty. It proves the migration chain and tooling before Phase 5 adds the `users`, `sessions`, and `skills` tables from the data model.
- `POST /health` now returns `405` in the error envelope; `GET /health` is unchanged.

## Verification record

**Date:** 2026-12-15  
**Environment:** Linux cloud container (fresh clone), Python 3.13.18, pip 26.3.1, Node.js 22.23.5, npm 10.9.9.  
**Resolved packages:** FastAPI 0.168.1, Starlette 1.10.0, SQLAlchemy 2.1.10, Alembic 1.20.1, Pydantic 2.14.4, pydantic-settings 2.16.4, pytest 9.2.0, Ruff 0.17.7.

These checks ran on Linux. The backend checks were repeated on Windows afterwards; see [Windows verification](#windows-verification).

| Check | Command | Result |
| --- | --- | --- |
| Automated tests | `python -m pytest` | 27 passed (config 10, database 5, migrations 3, error handling 8, health 1) |
| Lint | `ruff check .` | All checks passed |
| Formatting | `ruff format --check .` | All files already formatted |
| DB connectivity | `python -m app.db.check` | `Database connection OK: dialect=sqlite url=sqlite:///./skilltrack.db` |
| DB failure path | `DATABASE_URL=sqlite:////nonexistent/dir/x.db python -m app.db.check` | Clear failure message, exit status 1 |
| Migration upgrade | `alembic upgrade head` then `alembic current` | `0001_baseline (head)` |
| Migration downgrade | `alembic downgrade base` then `alembic upgrade head` | Both succeed; `current` empty after downgrade |
| Model drift | `alembic check` | `No new upgrade operations detected.` |
| Offline SQL | `alembic upgrade head --sql` | Generated without error |
| New revision formatting | `alembic revision -m "..."` (temporary, deleted) | Generated file was Ruff-formatted by the hook |
| Runtime | `uvicorn app.main:app` | `GET /health` 200 `{"status":"ok"}`; unknown path 404 with error envelope; `/docs` and `/openapi.json` 200 |
| CORS | `OPTIONS /health` with `Origin: http://localhost:5173` | `access-control-allow-origin: http://localhost:5173`; untrusted origin gets no CORS header (test) |
| Production guard | `APP_ENV=production` with weak secret | Start-up refused; secret not shown in the error |
| Dependency audit | `pip-audit --skip-editable` | No known vulnerabilities found |
| Frontend regression | `npm ci && npm run typecheck && npm run lint && npm run build` | All passed (frontend unchanged in this phase) |
| Clean-clone setup | Fresh `git clone`, then `backend/README.md` steps 1 to 5 with a generated secret | Install, `app.db.check`, `alembic upgrade head` (`0001_baseline (head)`), `alembic check`, 27 tests, Ruff, `/health` 200 and `/docs` 200; working tree stayed clean |

### Windows verification

**Date:** 2026-12-17  
**Environment:** Windows 11, PowerShell 5.1, Python 3.13.2, Git with `core.autocrlf=true`, fresh local clone. Package versions match the list above.

| Check | Result |
| --- | --- |
| Install with `py -3.13 -m venv .venv` | Succeeded |
| `python -m pytest` | 27 passed |
| `ruff check .` | All checks passed |
| `ruff format --check .` | Failed before `.gitattributes` because Git checked files out with CRLF; 19 files already formatted after it |
| `python -m app.db.check` | OK; an invalid path gives a clear failure message and exit status 1 |
| `alembic` upgrade, downgrade, upgrade, `check` | All succeeded; no drift detected |
| `uvicorn app.main:app` | `/health` 200, `/docs` 200, unknown path 404 with error envelope |

The frontend checks were not repeated on Windows.

## Phase 4 completion criteria review

| Criterion (roadmap) | Evidence | Met |
| --- | --- | --- |
| Phase 4.1 completed and verified | Roadmap and [Phase 4.1 record](01-project-foundation-plan.md), commit `96f7ab5`; frontend checks re-run above | Yes |
| Configured backend infrastructure | Settings, DB session, CORS, error handlers above | Yes |
| Database migration foundation | Alembic configured, baseline revision, round-trip and drift tests | Yes |
| Consistent error handling | Envelope tests for 404, 405, 409, 422, 429, 500 | Yes |
| Reproducible development conventions | `backend/README.md`, `.editorconfig`, Ruff config | Yes |

### Known limitations carried into Phase 5

All five were resolved in [Phase 5.1](../phase-5/01-registration-and-authentication.md#phase-4-carry-overs).

- No domain tables yet; the first Phase 5 migration adds them.
- Request-body size limit (16 KiB, `413`) is specified but not enforced yet, because there are no body-accepting endpoints. Implement it with the first write endpoint.
- `pip-audit` is still not a declared dev dependency; it was run ad hoc.
- No Python lockfile; dependencies use version ranges in `pyproject.toml`.
- The frontend has no automated formatter (Prettier not adopted). `.editorconfig` and ESLint define the current frontend conventions.
