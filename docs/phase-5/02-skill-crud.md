# Phase 5.2 — Secure, User-Owned Skill CRUD

**Status:** Implemented and verified in a Linux cloud environment on 2026-12-17. Awaiting project-owner review of the pull request.

## Scope

The second Phase 5 roadmap item, "Implement secure, user-owned skill CRUD", end to end: API and frontend pages. Creating a skill requires every field in the accepted contract (name, category, both proficiency levels, learning goal, optional deadline, progress), so those fields, their validation, and `GET /categories` are delivered here as well. Search and category filtering (`q`, `category`) and the dashboard summaries stay in their own later sub-phases.

| Area | Implementation |
| --- | --- |
| Category catalogue | `backend/app/core/categories.py` (11 fixed keys and labels) and `GET /api/v1/categories` in `backend/app/api/v1/categories.py` |
| Skill endpoints | `backend/app/api/v1/skills.py`: `GET`/`POST /skills`, `GET`/`PATCH`/`DELETE /skills/{skill_id}` |
| Validation | `backend/app/schemas/skill.py` |
| Ownership-scoped persistence | `backend/app/services/skills.py` |
| Frontend shell | `frontend/src/app/AppShell.tsx` (sidebar, mobile menu, sign-out), `frontend/src/app/router.tsx` (data router) |
| Skill pages | `frontend/src/features/skills/*`: `SkillsPage`, `SkillDetailPage`, `SkillFormPage`, `DeleteSkillDialog` |

No schema change: the `skills` table and its constraints came with migration `0002_domain_tables` in Phase 5.1.

### Design notes

- **Ownership.** The owner is always the session's user. Every read, update, and delete filters by `user_id`, and a missing skill and another user's skill give the same `404` body. A `user_id` sent by the client is rejected as an unknown field.
- **Writes** use the Phase 5.1 `AuthenticatedWrite` dependency: `401` without a session, then `403` for a missing or wrong `X-CSRF-Token` or an untrusted `Origin`, with no change made.
- **Validation** follows API specification sections 7 and 10. Names (1–120) and goals (1–2,000) are trimmed before the length check. `category` must be a catalogue key. `deadline` must be a `YYYY-MM-DD` string or `null` (timestamps, datetimes, and `20270201` are rejected); past dates are allowed. `progress` must be a JSON integer 0–100; `true`, `25.0`, `25.5`, and `"25"` are rejected. `PATCH` rejects an empty body and `null` for any field except `deadline`, where `null` clears the deadline. Progress changes never touch the proficiency levels.
- **Listing** is ordered by `created_at` descending, then `id` descending, with `page` (default 1) and `page_size` (default 20, maximum 100). A page past the end returns `200` with empty `items` and the real `total`.
- **Frontend** follows the Phase 3.5 wireframes: desktop table and mobile cards; page number kept in the URL (`?page=`); distinct empty and past-the-end states; separate Create and Edit pages with client-side checks that mirror the backend, field errors linked to their inputs, focus moved to the first invalid field after a failed submit, and a prompt before leaving with unsaved changes (in-app navigation via `useBlocker`, reload or close via `beforeunload`); Detail with "Not set" for no deadline, percent plus bar, and a "Completed" badge at 100%; a modal delete dialog that names the skill, starts on Cancel, closes on Escape, returns focus to Delete, and disables its buttons while pending; and one "Skill not found" state for missing, other users', and malformed ids. A `401` on any skill request signs the user out locally and the route guard sends them to Login, then back to the same page after signing in.
- **Router change.** `BrowserRouter` was replaced by `createBrowserRouter`, which `useBlocker` requires. With the data router, navigations are asynchronous, which exposed a race in the Phase 5.1 guard: right after sign-in, `GuestOnly` redirected to `/dashboard` and overrode the Login page's return path. `GuestOnly` now redirects to the same safe return path, so "sign in, then go back where you were" still works (checked in the browser run below).
- `FormField` moved from `features/auth` to `src/components` so the skill form can share it; `FieldShell` adds the same label, hint, and error wiring for `select` and `textarea`.

## Verification record

**Date:** 2026-12-17  
**Environment:** Linux cloud container (branch from `main` at `49de36b`), Python 3.13.18, Node.js 22.23.5, npm 10.9.9, Chromium through Playwright.  
**New packages:** none.

| Check | Command | Result |
| --- | --- | --- |
| Automated tests | `python -m pytest` | 137 passed (skills 61, auth 34, models 10, config 10, errors 8, database 5, body limit 4, migrations 4, health 1) |
| Lint and formatting | `ruff check .` and `ruff format --check .` | All checks passed; 44 files already formatted |
| Migrations | `alembic upgrade head`, `alembic check` | `0002_domain_tables (head)`; no drift (no model changes in this sub-phase) |
| Python dependency audit | `pip-audit -r requirements-dev.txt --require-hashes --disable-pip` | No known vulnerabilities found |
| Frontend checks | `npm run typecheck`, `npm run lint`, `npm run format:check`, `npm run build` | All passed |
| npm audit | `npm audit` | 0 vulnerabilities |
| End-to-end browser run | Backend (`uvicorn`, freshly migrated SQLite) + `npm run dev`, driven with Playwright | See below |

### What the skill tests cover

Categories (public, complete, no "Other"); create with defaults, trimming, deadline, and progress 100; every invalid value listed above for each field; required fields; limits counted after trimming; malformed JSON (`422`) and oversized bodies (`413`); `401` on all five endpoints without a session; `403` without a CSRF token, with a wrong token, and with an untrusted or missing `Origin`, each leaving the data unchanged; read; malformed id (`422`); empty list; ordering and pagination across three pages and past the end; tie-breaking by `id`; page values `0`, `-1`, `abc`, `0`, `101`, and `1.5`; maximum page size; partial `PATCH` leaving other fields and `created_at` unchanged while `updated_at` moves; clearing a deadline; changing every field; invalid `PATCH` bodies leaving the skill unchanged; permanent delete and repeated delete (`404`); another user getting identical `404`s for read, update, and delete while the owner's skill stays intact; and session refresh on skill requests.

### End-to-end browser run

| Step | Observed |
| --- | --- |
| Sign in, open My Skills | Sidebar shows Dashboard / My Skills with My Skills marked active; "No skills yet" with Add Skill |
| Submit an empty Add Skill form | Five field errors; focus moves to Skill name |
| Type a name | That field's error clears; focus stays in the field |
| Create `  Python  `, Technology, Beginner → Intermediate, goal, deadline 2027-02-01, progress 25 | Redirected to the new skill's page with "Skill created."; name trimmed; "February 1, 2027"; "25%" |
| Edit: progress 100, clear deadline, click Cancel and dismiss the prompt | "Discard your unsaved changes?"; stays on the Edit page |
| Save | "Changes saved."; Deadline "Not set"; "100%" with "Completed"; levels unchanged |
| Edit with progress `12.5` | "Enter a whole number from 0 to 100."; nothing sent |
| Leave through the sidebar with unsaved changes and accept the prompt | Navigates to My Skills |
| 22 skills | Page 1: 20 rows, newest first, "Page 1 of 2 · 22 skills", Previous disabled. Next: URL `?page=2`, 2 rows, Next disabled. Browser Back returns to page 1 |
| Open `/skills?page=9` | "No skills on this page" with "Go to page 1", which works |
| Delete: open dialog | "Delete “Python”?"; focus on Cancel |
| Press Escape | Dialog closes; focus back on Delete; nothing deleted |
| Confirm delete | My Skills with "“Python” was deleted."; total 21 |
| Open the deleted skill's URL, and `/skills/not-a-uuid` | "Skill not found" |
| Second account opens the first account's skill and its Edit page | "Skill not found" for both; its own list is empty |
| 375 px and 320 px wide: My Skills, Add Skill, Skill Detail | Cards instead of the table; no horizontal overflow |
| Mobile menu | Opens with `aria-expanded="true"` and focus on Dashboard; Escape closes it and returns focus to Menu; choosing a link closes it |
| Cookies cleared, then Next | Sent to Sign in; after signing in, returned to `/skills?page=2` |
| Signed out, open `/dashboard?tab=x`, sign in | Returned to `/dashboard?tab=x` (Phase 5.1 behaviour kept after the router change) |

### Not verified in this sub-phase

- Windows: neither the Phase 5.1 nor the Phase 5.2 tests have been run on Windows yet.
- Automated frontend tests: there is still no frontend test runner. The browser run above was scripted with Playwright but is not committed; frontend test tooling belongs to the roadmap item "Add automated unit and integration tests".
- Screen-reader testing and a contrast audit are left to the roadmap item "Review accessibility, validation, and responsive behavior".

## Completion criteria

| Criterion | Evidence | Met |
| --- | --- | --- |
| Signed-in users can create, read, list, update, and permanently delete their own skills | Skill tests; browser run | Yes |
| Another user's skills are never listed, read, changed, or deleted, and are not disclosed | Ownership tests; second-account browser check | Yes |
| All fields validated as specified, with the standard error envelope | Validation tests | Yes |
| Writes require CSRF token and trusted origin; reads and writes require a session | CSRF, origin, and `401` tests | Yes |
| Pagination defaults, maximum, ordering, and past-the-end behaviour as specified | Pagination tests; browser run | Yes |
| Frontend list, detail, create, edit, and delete follow the Phase 3.5 contract on desktop and mobile | Browser run | Yes |
