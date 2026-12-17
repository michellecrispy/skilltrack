# SkillTrack Backend

FastAPI service for SkillTrack. Phase 4.2 provides the infrastructure only: centralized settings,
database connection and session management, Alembic migrations, and the standard API error
envelope. Authentication, skills, and other domain features arrive in Phase 5.

## Requirements

- Python 3.11 or newer (verified with 3.13)
- No database server: local development uses a SQLite file

All commands below run from the `backend/` directory.

## 1. Install

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
python -m pip install -e ".[dev]"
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
| `SESSION_SECRET` | none (required) | Server secret for session/CSRF work in Phase 5. |
| `SESSION_COOKIE_SECURE` | `false` | `Secure` cookie flag. Must be `true` in production. |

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
`alembic.ini`. The only revision so far is `0001_baseline`, which creates no tables.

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
```

## Tests

`python -m pytest` runs without a `.env` file: `tests/conftest.py` sets test-only values and an
in-memory database, and the migration tests use temporary SQLite files.
