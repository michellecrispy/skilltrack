# Development Roadmap

**Current status:** Phase 5 — MVP Implementation. Phase 4 completed on 2026-12-15. Phase 5.1 (registration and authentication) completed on 2026-12-17. Phase 5.2 (skill CRUD) implemented and verified on 2026-12-17, pending project-owner review.

**Current task:** Review [Phase 5.2 — Secure, User-Owned Skill CRUD](phase-5/02-skill-crud.md). The next sub-phase starts after that review.

This roadmap describes the intended sequence. Dates and completion status will be updated as work progresses; a phase is not complete until its deliverables have been reviewed.

## Phase 1 — Scope and Requirements

- [x] Create the public GitHub repository
- [x] Draft project scope and MVP boundaries
- [x] Draft functional and non-functional requirements
- [x] Confirm category model
- [x] Review and approve requirements baseline

**Deliverables:** README, project scope, requirements, roadmap, and decision log.

## Phase 2 — Use Cases and User Flows

- [x] Identify actors and system boundaries
- [x] Create and review the use case diagram
- [x] Review and accept descriptions for key use cases
- [x] Map primary and alternate user flows
- [x] Review flows against the requirements

**Deliverables:** accepted use case diagram, reviewed use case descriptions, and accepted user-flow documentation.

## Phase 3 — Technical and UI Design

- [x] Phase 3.1 — Define and accept application architecture (React → FastAPI → SQLite for local development)
- [x] Phase 3.2 — Design and accept database entities and relationships ([Data Model](phase-3/02-data-model.md))
- [x] Phase 3.3 — Define and accept authentication and session strategy ([Authentication Strategy](phase-3/03-authentication-strategy.md))
- [x] Phase 3.4 — Review and accept API endpoints and validation contracts ([API Specification](phase-3/04-api-specification.md))
- [x] Phase 3.5 — Draft and accept wireframes and responsive UI behavior ([UI Wireframes](phase-3/05-ui-wireframes.md))
- [x] Record significant decisions

**Phase 3.1 complete:** Architecture review accepted. SQLite is selected for local development and the initial MVP; PostgreSQL remains a production option subject to hosting needs. Migration guidance is recorded in DEC-003.

**Phase 3.2 complete:** Permanent skill deletion, UUID identifiers, normalized email, and the fixed built-in category catalogue are accepted.

**Phase 3.3 complete:** Server-managed cookie sessions are accepted, with a seven-day inactivity lifetime, token-hash persistence, logout revocation, CSRF protection, and explicit origin/CORS controls.

**Phase 3.4 complete:** API endpoints, 120/2,000-character text limits, 8–128-character password policy, default 20 / maximum 100 pagination, CSRF bootstrap and validation, session refresh/expiry/logout, rate limits, and response/error contracts are accepted.

**Phase 3.5 complete:** Soft Productivity, desktop sidebar, compact mobile menu, desktop skill table/mobile cards, separate Create/Edit pages, responsive breakpoints, accessible dialogs, and loading/empty/error states are accepted.

**Deliverables:** accepted architecture overview, accepted data model, API specification, and wireframes.

## Phase 4 — Project Foundation

### Phase 4.1 — Initial Project Setup and Verification

- [x] Set up frontend and backend projects.
- [x] Create local environment files and development environments.
- [x] Configure frontend and backend linting.
- [x] Configure baseline automated testing.
- [x] Implement and verify the health endpoint.
- [x] Verify frontend development and production preview.
- [x] Verify backend runtime and API documentation.
- [x] Review dependency security and compatibility.
- [x] Verify repository hygiene.
- [x] Document local setup and verification.
- [x] Commit and synchronize the foundation implementation.

**Status:** Completed on 2026-11-27.

**Implementation commit:** `96f7ab5`

**Deliverables:** Verified frontend and backend scaffolds, local development environment, initial automated checks, and foundation documentation.

### Phase 4.2 — Backend and Development Foundation

- [x] Configure centralized backend application settings.
- [x] Integrate environment variables into application configuration.
- [x] Configure database connection and session management.
- [x] Initialize SQLAlchemy and Alembic migration infrastructure.
- [x] Establish baseline API error handling.
- [x] Establish code formatting conventions.
- [x] Verify database connectivity and migration workflow.
- [x] Document reproducible development setup.
- [x] Review and verify Phase 4 completion criteria.

**Status:** Completed on 2026-12-15. Reviewed and merged by the project owner (PR #1); Windows setup verification followed in PR #2. Verification record: [Phase 4.2 — Backend and Development Foundation](phase-4/02-backend-development-foundation.md).

**Deliverables:** Configured backend infrastructure, database migration foundation, consistent error handling, and reproducible development conventions.

**Phase 4 completion gate:** Both Phase 4.1 and Phase 4.2 must be completed and verified before proceeding to Phase 5 — MVP Implementation. **Gate closed on 2026-12-15.**

## Phase 5 — MVP Implementation

Each item below is delivered as one sub-phase (5.1, 5.2, ...) with its own verification record in `docs/phase-5/`.

- [x] Phase 5.1 — Implement registration and authentication
- [x] Phase 5.2 — Implement secure, user-owned skill CRUD
- [ ] Implement categories, proficiency levels, goals, and deadlines
- [ ] Implement progress tracking and dashboard summaries
- [ ] Implement search and category filtering
- [ ] Add automated unit and integration tests
- [ ] Review accessibility, validation, and responsive behavior

**Deliverables:** tested MVP ready for deployment.

### Phase 5.1 — Registration and Authentication

- [x] Close Phase 4 carry-overs: domain tables and migration, 16 KiB request-body limit (`413`), `pip-audit` as a dev dependency, hashed Python lockfiles, and Prettier for the frontend.
- [x] Register, log in, log out, and read the current user through `/api/v1/auth`.
- [x] Server-side sessions with hashed tokens, seven-day inactivity lifetime, and refresh on use.
- [x] CSRF token and trusted-origin checks; authentication rate limits.
- [x] Login and Register pages, protected-route guard, and sign-out in the frontend.
- [x] Verify with automated tests and an end-to-end browser run.

**Status:** Completed on 2026-12-17. Reviewed and merged by the project owner (PR #3). Verification record: [Phase 5.1 — Registration and Authentication](phase-5/01-registration-and-authentication.md).

### Phase 5.2 — Secure, User-Owned Skill CRUD

- [x] `GET /api/v1/categories` with the fixed 11-category catalogue.
- [x] Create, list (paginated), read, update, and permanently delete skills through `/api/v1/skills`, scoped to the signed-in user, with non-disclosing `404`s.
- [x] Backend validation for every skill field (name, category, proficiency levels, learning goal, deadline, progress) and for pagination.
- [x] CSRF token and trusted-origin checks on skill writes.
- [x] Signed-in layout (sidebar and mobile menu) and the My Skills, Skill Detail, Add Skill, and Edit Skill pages with delete confirmation.
- [x] Verify with automated tests and an end-to-end browser run.

**Status:** Implemented and verified on 2026-12-17; pending project-owner review. Search and category filtering are not part of this sub-phase. Verification record: [Phase 5.2 — Secure, User-Owned Skill CRUD](phase-5/02-skill-crud.md).

## Phase 6 — Deployment and Portfolio Polish

- [ ] Choose and configure hosting and persistent database storage
- [ ] Deploy the application
- [ ] Verify persistence, authentication, and data isolation in the deployed environment
- [ ] Add screenshots and a demo link when available
- [ ] Review documentation and repository presentation
- [ ] Create a release when acceptance criteria are met

**Deliverables:** verified public demo (if hosting is available), release notes, and polished portfolio documentation.

## Working Agreement

- Keep project status truthful and current.
- Prefer small, focused commits with descriptive messages.
- Update documentation when scope or technical decisions change.
- Do not mark a task complete until its output has been checked.
