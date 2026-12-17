# SkillTrack Backend

FastAPI service for SkillTrack: centralized settings, database sessions, Alembic migrations, the
standard API error envelope (Phase 4.2), and account registration, login, logout, and
server-side sessions (Phase 5.1), and user-owned skill CRUD (Phase 5.2). Search, filtering, and the
dashboard arrive in later Phase 5 sub-phases.

## Requirements

- Python 3.11 or newer (verified with 3.13)
- No database server: local development uses a SQLite file

All commands below run from the `backend/` directory.

## 1. Install

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
python -m pip install --require-hashes -r requirements-dev.txt
python -m pip install --no-deps -e .
```

`requirements-dev.txt` (and `requirements.txt` for runtime-only installs) pin every package with
hashes for Python 3.11+ on Windows, macOS, and Linux, so every machine installs the same versions.
`pyproject.toml` keeps the allowed version ranges. After changing a dependency there, regenerate
both lockfiles with [uv](https://docs.astral.sh/uv/) (`python -m pip install uv`):

```bash
uv pip compile pyproject.toml --extra dev --universal --python-version 3.11 --generate-hashes -o requirements-dev.txt
uv pip compile pyproject.toml --universal --python-version 3.11 --generate-hashes -o requirements.txt
```

On Windows, `python` may point to an older version than 3.11, and the install then fails. Run `py -0p`
to list the installed versions, then create the environment with a specific one, for example
`py -3.13 -m venv .venv`. After activation, `python` uses that version.

## 2. Configure environment variables

```bash
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SESSION_SECRET
```

Settings are defined in `app/core/config.py` and loaded from process environment variables first,
then from `.env` in the current directory. `.env` is ignored by Git.

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_ENV` | `development` | `development`, `test`, or `production`. |
| `DATABASE_URL` | `sqlite:///./skilltrack.db` | SQLAlchemy URL. Relative SQLite paths resolve from the working directory. |
| `DATABASE_ECHO` | `false` | Log SQL statements. |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | Trusted frontend origin(s) for credentialed CORS, comma-separated. `*` is rejected. |
| `SESSION_SECRET` | none (required) | Server secret used to derive session-bound CSRF tokens. |
| `SESSION_COOKIE_SECURE` | `false` | `Secure` cookie flag. Must be `true` in production. |
| `SESSION_LIFETIME_DAYS` | `7` | Session inactivity lifetime; refreshed on each authenticated request. |
| `MAX_REQUEST_BODY_BYTES` | `16384` | Larger request bodies get `413 payload_too_large`. |
| `RATE_LIMIT_WINDOW_SECONDS` | `900` | Rolling window for the authentication rate limits. |
| `REGISTER_LIMIT_PER_IP` | `5` | Registration attempts per client IP per window. |
| `LOGIN_LIMIT_PER_IP` | `10` | Login attempts per client IP per window. |
| `LOGIN_FAILURE_LIMIT_PER_EMAIL` | `5` | Failed logins per normalized email per window (unknown emails included). |

With `APP_ENV=production` the app refuses to start if `SESSION_SECRET` is the example placeholder
or shorter than 32 characters, or if `SESSION_COOKIE_SECURE` is not `true`. Validation errors never
echo the submitted values.

## 3. Verify the database connection

```bash
python -m app.db.check
# Database connection OK: dialect=sqlite url=sqlite:///./skilltrack.db
```

The command exits with status 1 and prints the reason if the database cannot be opened.

SQLite connections created by `app.db.session.create_db_engine` enable `PRAGMA foreign_keys=ON`.
Routes get a request-scoped SQLAlchemy session through the `get_db` dependency, which rolls back on
error and always closes the session.

## 4. Database migrations (Alembic)

```bash
alembic upgrade head          # create or update the schema
alembic current               # show the applied revision
alembic history               # list revisions
alembic check                 # confirm models and migrations are in sync
alembic downgrade -1          # undo the latest revision
```

Alembic reads `DATABASE_URL` through the same settings class as the app, so there is no URL in
`alembic.ini`. Revisions: `0001_baseline` (empty) and `0002_domain_tables` (`users`,
`user_sessions`, `skills`).

Adding a schema change (Phase 5 onward):

1. Define or change models in a module under `app/db/` and import it in `app/db/models.py`.
2. `alembic revision --autogenerate -m "short description"`. Ruff formats the new file automatically.
3. Review the generated file. Autogenerate is a draft, not a guarantee.
4. `alembic upgrade head`, then `alembic downgrade -1` and `alembic upgrade head` again to check
   the downgrade path.
5. Run the test suite, which includes migration round-trip and model drift checks.

SQLite migrations use Alembic batch mode, and constraint names follow the naming convention in
`app/db/base.py` so that migrations stay portable to PostgreSQL (DEC-003).

## 5. Run the API

```bash
uvicorn app.main:app --reload
```

- Health check: <http://127.0.0.1:8000/health>
- Swagger UI: <http://127.0.0.1:8000/docs>

## Authentication API

All endpoints live under `/api/v1/auth` (see the [API specification](../docs/phase-3/04-api-specification.md)).

| Method and path | Success | Notes |
| --- | --- | --- |
| `POST /register` | `201` `{id, name, email}` | No session is started. `409` for a duplicate email (case-insensitive). |
| `POST /login` | `200` `{user, csrf_token}` | Sets the `skilltrack_session` cookie. Same `401` for unknown email and wrong password. |
| `POST /logout` | `204` | Needs `X-CSRF-Token`. Revokes only the current session and clears the cookie. |
| `GET /me` | `200` `{user, csrf_token}` | `401` without a live session. Refreshes the seven-day window. |

- **Passwords** are hashed with Argon2id (`argon2-cffi`). Registration accepts 8 to 128 characters
  and never trims passwords.
- **Sessions:** the cookie holds a random opaque token; the database stores only its SHA-256 hash.
  The cookie is `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`, and `Secure` when
  `SESSION_COOKIE_SECURE=true`. A new token is issued on every login.
- **CSRF:** the CSRF token is an HMAC of the session token hash keyed by `SESSION_SECRET`, so it is
  bound to one session and never stored. State-changing authenticated requests need it in
  `X-CSRF-Token` and an `Origin` listed in `FRONTEND_ORIGIN`; otherwise `403`. Register and login
  check the `Origin` too.
- **Rate limits** are kept in memory per process, which suits local development and a single
  instance. Several workers or instances need a shared store. The client IP is the direct peer
  address; `X-Forwarded-For` is ignored until a trusted proxy is configured.
- **Body limit:** requests over 16 KiB get `413` before reaching any route, including chunked
  uploads without `Content-Length`.

Route code uses the dependencies in `app/api/deps.py`: `Authenticated` for safe methods and
`AuthenticatedWrite` (session, origin, and CSRF checks) for `POST`, `PATCH`, and `DELETE`.


## Skills and categories API

Under `/api/v1` (see the [API specification](../docs/phase-3/04-api-specification.md), section 5).

| Method and path | Success | Notes |
| --- | --- | --- |
| `GET /categories` | `200` `{items: [{key, label}]}` | Public. The fixed catalogue of 11 categories. |
| `GET /skills?page=&page_size=` | `200` `{items, page, page_size, total}` | Newest first, then `id`. Default 20, maximum 100. |
| `POST /skills` | `201` skill | Needs `X-CSRF-Token`. `progress` defaults to `0`, `deadline` to `null`. |
| `GET /skills/{id}` | `200` skill | `404` when missing **or** owned by someone else. |
| `PATCH /skills/{id}` | `200` skill | Needs `X-CSRF-Token`. Any non-empty subset; `deadline: null` clears it. |
| `DELETE /skills/{id}` | `204` | Needs `X-CSRF-Token`. Permanent; a repeat gives `404`. |

- **Ownership:** the owner always comes from the session; every query filters by it, and a
  `user_id` field in a body is rejected as an unknown field.
- **Validation** (`app/schemas/skill.py`): names (1–120) and learning goals (1–2,000) are trimmed
  before the length check; `category` must be a catalogue key (`app/core/categories.py`); levels
  are `beginner`, `intermediate`, `advanced`, `expert`; `deadline` is `YYYY-MM-DD` or `null`, past
  dates allowed; `progress` is an integer 0–100, and booleans, fractions, and numeric strings are
  rejected. Unknown fields, malformed ids, and bad page values give `422`.
- Search (`q`) and category filtering are a later sub-phase.
## API error format

Every error uses the envelope accepted in the API specification:

```json
{ "error": { "code": "validation_error", "message": "The request contains invalid fields.",
             "field_errors": { "progress": ["Input should be less than or equal to 100"] } } }
```

`app/core/errors.py` maps framework errors (404, 405, 422, malformed JSON) and unexpected
exceptions (500, `internal_error`, no stack trace or internals) to this shape. Route and service
code raises `ApiError(status_code, code=None, message=None, field_errors=None, headers=None)`.
Default codes: `bad_request`, `unauthorized`, `forbidden`, `not_found`, `method_not_allowed`,
`conflict`, `payload_too_large`, `validation_error`, `rate_limited`, `internal_error`.

## Code formatting

- Ruff is the single formatter and linter for Python: 100-character lines, double quotes, LF line
  endings, import sorting. Configuration lives in `pyproject.toml`.
- The repository `.editorconfig` sets UTF-8, LF, final newlines, and indentation (4 spaces for
  Python, 2 for TypeScript, JSON, and other files).
- Before committing:

```bash
ruff format .
ruff check .
python -m pytest
pip-audit -r requirements-dev.txt --require-hashes --disable-pip   # known-vulnerability check
```

## Tests

`python -m pytest` runs without a `.env` file: `tests/conftest.py` sets test-only values and an
in-memory database, and the migration tests use temporary SQLite files.
