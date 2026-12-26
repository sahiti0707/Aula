# Aula LMS — Complete Project Context Transfer Document

**Purpose:** This document transfers the complete accumulated understanding of the Aula LMS project from Person 2's development session to a fresh OpenCode session. The next repository is an updated continuation of the SAME project, developed by another developer from the partially completed R1.1 codebase.

**Inspection basis:** Repository at `C:\Users\derao\Downloads\Aula-main\Aula-main`. Verified directly: backend modules (`admin, ai_assistant, completion, enrollments, groups, materials, mfa, workspaces, identity, learning, assessments, courses, entitlements, access, demo`), frontend routes (`admin, ai, analytics, classrooms, courses, grades, materials, people, settings, assessments, calendar`), migrations (`0001_r1_core`, `0002_r1_1_features`), 8 test suites (38 tests), demo-data, types, API client, and demo-provider. This is NOT a git repository (no `.git` directory).

---

## 1. PROJECT BACKGROUND

### Original Purpose and Product Vision

Aula is a multi-tenant Learning Management System (LMS) built from the **"LMS Platform — Technical Blueprint and Execution Plan"** (PDF at repo root). It treats organizations and independent instructors as **workspaces**, with workspace-scoped membership, roles, courses, enrollment, assessments, and entitlements. The product enables faculty to create courses, deliver lessons, run assessments, and grade students; students to learn, track progress, and take assessments; and admins to manage workspaces, usage, and compliance.

### Technology Stack

| Layer | Technology | Details |
|-------|-----------|---------|
| Monorepo | npm workspaces | Root `package.json` with `apps/web` workspace |
| Frontend | Next.js 16 (App Router, Turbopack) | `apps/web`, port 3000, `src/app/` routes, `src/components/`, `src/lib/` |
| Backend | FastAPI modular monolith | `apps/api`, port 8000, Python 3.12+, SQLAlchemy 2.0, Alembic migrations |
| Persistence (demo) | In-memory adapter | `apps/api/app/adapters/demo/repository.py`, seeded fresh on each backend restart |
| Persistence (target) | PostgreSQL 16 | `LMS_DATABASE_URL`, migrations in `apps/api/migrations/versions/` |
| Auth | Demo session cookie | `lms_demo_session` HttpOnly cookie; bearer token alternative |
| AI | Mock provider | `apps/api/app/adapters/llm/mock_adapter.py` implements `LLMProvider` protocol |
| Styling | Tailwind CSS | `globals.css` + per-page style files, dark mode via `data-theme` |
| Testing | pytest (backend) | 8 test suites, 38 tests |
| E2E | Playwright | Configured but no R1.1 specs written |

### Architecture and Module Responsibilities

The backend is organized as a **modular monolith** under `apps/api/app/`:

- **`kernel/`** — Configuration (`settings.py`), request context (`context.py`), dependencies (`dependencies.py`), clock (`clock.py`), errors (`errors.py`), IDs (`ids.py`), database base (`database.py`).
- **`identity/`** — Global users, revocable sessions, demo session issuance.
- **`workspaces/`** — Tenants, memberships, roles, invitations, policies.
- **`entitlements/`** — Plan features, delegation, usage limits.
- **`courses/`** — Courses, modules, lessons, scheduled sessions.
- **`access/`** — Enrollments and centralized access grants (single learner-content access decision point: `AccessService`).
- **`learning/`** — Learner progress and activity.
- **`assessments/`** — Question registry, attempts, autosave, grading, gradebook.
- **`materials/`** — Course materials (file/link/youtube/text), CRUD, access grants.
- **`groups/`** — Classrooms (internal naming kept as "groups" to avoid DB churn), memberships, roster management. Mounted at `/api/v1/workspaces/{workspace_id}/classrooms`.
- **`ai_assistant/`** — AI exam generation, AI tutor chat, AI lesson summaries.
- **`completion/`** — Course completion rules and derived completion status.
- **`enrollments/`** — Bulk course enrollment CSV preview/confirm, invitations for non-members.
- **`mfa/`** — TOTP MFA enrollment, challenge, validate, recovery codes, rate limiting.
- **`admin/`** — Workspace suspension/reactivation, audit logs, usage metrics.
- **`demo/`** — Demo bootstrap, demo data seeding.

**Core architectural rules** (from `README.md`, must not be violated):

1. Every customer is a workspace; roles never cross workspace boundaries.
2. Authentication, authorization, entitlements, and course access are separate decisions.
3. Tenant APIs use `/api/v1/workspaces/{workspace_id}/...` paths.
4. Enrollment and content access are separate records and decisions.
5. Attempt deadlines are authoritative on the server; question snapshots protect historical attempts.
6. **AI output is always a draft until reviewed and approved.**
7. The Next.js app contains no domain backend; FastAPI owns business logic.

### Original Blueprint and Important Requirements

From `docs/architecture/overview.md` and `README.md`:

- **R1:** Organization workflow, course delivery, assessments, and grading. (Complete)
- **R1.1:** AI assistance, groups/classrooms, approvals, administration insights. (In progress — substantially advanced)
- **R2:** Payments, public catalog, certificates, commercial capabilities. (Not started)
- **R3:** Settlement and payouts (configurable). (Not started)

**Production launch gaps** (from architecture overview, must be closed before real pilot):

- PostgreSQL 16 persistence, composite tenant foreign keys, RLS on every tenant table
- Opaque hashed server sessions, CSRF middleware, email verification, rate limiting
- Generated OpenAPI TypeScript client and automated cross-tenant route tests
- S3-compatible private file storage and signed upload/download flows
- Transactional outbox, Celery workers, provider adapters
- Database backups, point-in-time recovery, restore drill, observability, load tests
- The five Playwright critical journeys from the blueprint

---

## 2. DEVELOPMENT HISTORY

### What Person 1 Implemented in R1

Person 1 built the complete R1 vertical slice:

**Backend (`apps/api/`):**
- Next.js frontend + FastAPI backend monorepo structure
- Workspace-based multi-tenancy with roles (student, faculty, admin/owner)
- Demo authentication (`lms_demo_session` cookie or bearer token), role impersonation
- `RequestContext(user_id, workspace_id, membership_id, role, permissions)`; `AccessService` as single learner-content access decision
- Courses, modules, lessons
- Student progress tracking (lesson completion, progress percentages)
- Assessment attempt engine: server deadlines (`deadline_at = started_at + duration`, capped by `available_until`), per-question versioned autosave (`409 stale_version`), `410 attempt_closed`, idempotent start/submit, objective grading
- Gradebook
- Learning materials (basic CRUD)
- Initial SQLAlchemy models + `0001_r1_core.py` migration (RLS via `app.workspace_id`/`app.user_id` transaction settings, offline-only)
- `InMemoryDemoRepository` implementing every repository protocol; `Clock` injectable
- 16 backend tests passing

**Frontend (`apps/web/`):**
- Dashboard, course catalog, course player, lesson completion
- Assessment runner with deadline behavior, autosave, grading flows
- Gradebook, people management, calendar, workspace settings
- Login page, demo workspace seed
- `DemoProvider` state management + localStorage persistence

**Limitations of R1:** In-memory persistence only, demo auth only, no live PostgreSQL, no real email/AI/payment providers.

### What Person 2 Implemented and Changed in R1.1

Person 2 took over the R1 codebase and extended it substantially. Key changes:

**Backend features added (all tested):**

| Feature | Module | Description |
|---------|--------|-------------|
| Classrooms / Groups | `modules/groups/` (models, repository, schemas, service, router) | 10 endpoints under `/workspaces/{id}/classrooms`: CRUD, roster, bulk add, server-side search, pagination. Cross-workspace access returns 404. Membership does NOT bypass course access. |
| AI lesson summaries | `modules/ai_assistant/` | Generate (draft) → edit → publish workflow. Drafts invisible to students until published. |
| AI question approval → question bank | `modules/ai_assistant/` | Generate exam draft → faculty approves → questions copied to approved question bank. Learners cannot read the bank. |
| Gradebook CSV export | `modules/assessments/` | `GET /courses/{id}/gradebook/export` returns CSV with `text/csv` content type. |
| Course completion rules | `modules/completion/` | Faculty configures `min_progress_pct`, require-all-lessons, require-all-assessments. Student completion-status view. |
| Bulk course enrollment CSV | `modules/enrollments/` | Preview → confirm pattern with single-use, user-bound tokens. Duplicates, invites for non-members, invalid records handled. |
| TOTP MFA | `modules/mfa/` | AES-256-GCM encrypted secrets, argon2id recovery codes (10), single-use challenges, rate limiting (5 failures/15min), replay protection. |
| Admin console | `modules/admin/` | Workspace suspend/reactivate, audit logs (append-only trigger), usage metrics with quota warnings. |
| PostgreSQL GroupRepository | `adapters/postgres/group_repository.py` | Only Groups module has a PostgreSQL repository implementation (not live-verified). |

**Database:**
- `0002_r1_1_features.py` migration: 7 new tables (`groups`, `group_memberships`, `ai_summaries`, `course_completion_rules`, `mfa_secrets`, `audit_logs`, `usage_metrics`), `users.is_platform_admin` column, composite tenant FKs, RLS policies, append-only audit trigger, indexes. Offline-render verified via `alembic upgrade head --sql`.

**Frontend:**

| Feature | Files | Description |
|---------|-------|-------------|
| Dark mode | `demo-provider.tsx`, `header.tsx`, `globals.css` | Theme state persisted to localStorage, `data-theme="dark"` on `<html>`, toggle in header |
| Responsive layout | `globals.css`, `styles/responsive.css` | Breakpoints 1400→540px, sidebar drawer at 1100px |
| Materials (Google Classroom Classwork) | `app/materials/page.tsx` | Topics, file/link/YouTube/text types, real file picker with preview, edit/delete, filter chips |
| AI Exam Generator | `app/ai/exam-generator/page.tsx` | Configure pattern/count/marks/difficulty → generate draft → review → approve (currently demo-state only) |
| AI Tutor | `app/ai/tutor/page.tsx` | Chat sessions with AI tutor (demo-state replies) |
| AI Lesson Summaries | `app/ai/summaries/page.tsx` | Generate/edit/publish summaries |
| Classroom management | `app/classrooms/page.tsx`, `app/classrooms/[classroomId]/page.tsx` | Listing page, roster page with add/remove/bulk/CSV import/search/pagination, fully wired to live backend API |
| Admin console page | `app/admin/page.tsx` | Workspace/plan management UI |
| Analytics page | `app/analytics/page.tsx` | Usage dashboard UI |
| Sidebar nav | `components/layout/sidebar.tsx` | Classrooms nav for faculty/student |
| Header | `components/layout/header.tsx` | Dark mode toggle |
| API client | `lib/api/client.ts`, `lib/api/classrooms.ts`, `lib/api/summaries.ts`, `lib/api/admin.ts` | Cookie-session API client, `ensureBackendSession(role)` bootstrap |
| Types | `lib/types.ts` | Classroom, Material, AIExamRequest, GeneratedExam, GeneratedQuestion, AIChatSession, AIChatMessage types |
| Demo data | `lib/demo-data.ts` | Seeded classroom demo data |

**Important implementation details:**
- Classroom module internal naming kept as "groups"/`Group*` but UI labels as "Classroom" (to avoid DB churn)
- Faculty/admin both map to the Owner demo user ID (only Owner holds `member.manage`/`member.invite`)
- AI output is always draft until approved (architectural rule #6)
- In-memory data seeded fresh on backend restart; no state survives restart
- `MockLLMProvider` returns deterministic drafts (no API key needed)
- MFA dev key: `MFA_ENCRYPTION_KEY` env var, falls back to `_DEV_KEY` derived from `"aula-dev-mfa-key"`

### Features Added, Modified, or Removed

**Added in R1.1:** Classrooms/groups module, AI assistant (exams, tutor, summaries), completion rules, bulk enrollment, MFA, admin/audit/usage, PostgreSQL GroupRepository, dark mode, responsive layout, Google Classroom materials, classroom frontend pages.

**Modified:** Materials reworked to Google Classroom Classwork style (removed "minutes" field, added module/lesson linking, filter chips); container.py and main.py wired with new services and routers; demo adapter extended with new collections; types.ts extended; demo-data.ts extended; demo-provider.tsx extended with classroom state/actions.

**Removed:** None known.

---

## 3. ALL IMPORTANT PROJECT DECISIONS

### Decisions Made During Conversations

| Decision | What was decided | Why | Current agreed behaviour |
|----------|-----------------|-----|-------------------------|
| Classroom internal naming | Keep "groups"/`Group*` internally, UI labels as "Classroom" | Avoid database churn and migration complexity | `apps/api/app/modules/groups/` folder, `GroupRecord`/`GroupMembershipRecord` dataclasses, `groups` table |
| In-memory demo adapter for classroom persistence | No live PostgreSQL for R1.1 demo | No PostgreSQL server available | `InMemoryDemoRepository` has `classrooms` and `classroom_memberships` collections with transaction snapshot rollback |
| Mock LLM provider | Deterministic drafts, no API key | No real AI provider credentials | `MockLLMProvider` implements `LLMProvider` protocol |
| Material types | file, link, youtube, text | Blueprint scope | `Material` type with `materialType` field |
| Roles | student, faculty, admin/owner; only faculty can create classrooms/materials | Blueprint role model | `can("member.manage")` / `can("member.invite")` gates |
| AI draft until approved | Architectural rule #6 | Quality control | `AIExamRequest.status` = "draft" until approved; `ai_summaries.status` = "draft" until published |
| MFA security design | AES-256-GCM secrets, argon2id recovery codes, 10 codes, single-use challenges, rate limiting | Security best practice | `mfa/service.py` implements all of this |
| Faculty/admin demo mapping | Both map to Owner demo user ID | Only Owner holds `member.manage`/`member.invite` in demo seed | `DEMO_USER_BY_ROLE` in `client.ts` maps faculty/admin to `000...101` |

### Decisions That Were Changed Later

- **None explicitly documented as changed.** The classroom module was originally named "groups" internally and kept that way throughout (no rename).

### Requirements That Must Not Be Accidentally Reversed

- Tenant isolation: every repository method filters `workspace_id`; cross-workspace access returns 404
- AI output is draft until approved
- Enrollment and content access are separate (classroom membership does NOT grant course access — verified by `test_classroom_membership_does_not_bypass_course_access`)
- Attempt deadlines are authoritative on the server
- Modular-monolith architecture: FastAPI owns business logic, Next.js contains no domain backend
- Internal `groups`/`Group*` naming for classrooms compatibility

---

## 4. CURRENT R1.1 KNOWLEDGE

### Completed Features

| Feature | Status | Verification |
|---------|--------|--------------|
| Classroom management (full stack) | COMPLETE AND VERIFIED (in-memory) | 9 pytest tests + live API contract 25/25 |
| AI lesson summaries | IMPLEMENTED, backend tested | 1 pytest test |
| AI question approval → bank | IMPLEMENTED, backend tested | 1 pytest test |
| Gradebook CSV export | IMPLEMENTED, backend tested | 3 pytest tests |
| Course completion rules | IMPLEMENTED, backend tested | 1 pytest test |
| Bulk course enrollment CSV | IMPLEMENTED, backend tested | 1 pytest test |
| TOTP MFA | IMPLEMENTED, backend tested | 2 pytest tests |
| Admin console + usage + audit | IMPLEMENTED, backend tested | 2 pytest tests |
| PostgreSQL GroupRepository | IMPLEMENTED (code only) | Import check + protocol method presence |
| Migration `0002_r1_1_features` | IMPLEMENTED (offline-render verified) | `alembic upgrade head --sql` success |
| Dark mode + responsive | IMPLEMENTED (frontend) | Build/lint clean |
| Materials (Google Classroom Classwork) | IMPLEMENTED (frontend) | Build/lint clean |
| AI Exam Generator page | IMPLEMENTED (demo-state only) | Build/lint clean |
| AI Tutor page | IMPLEMENTED (demo-state only) | Build/lint clean |
| AI Lesson Summaries page | IMPLEMENTED | Build/lint clean |
| Admin page | IMPLEMENTED | Build/lint clean |
| Analytics page | IMPLEMENTED | Build/lint clean |

### Partially Completed Features

| Feature | What's done | What's missing |
|---------|-------------|----------------|
| MFA frontend | None | Enrollment screen (setup → QR/secret → verify → recovery codes), login challenge screen (TOTP or recovery code) |
| Completion rules UI | None | Faculty configuration form, student status view |
| Bulk enrollment UI | None | CSV upload → preview → confirm → result report workflow |
| AI approval UI | Generator page is demo-state | Wire to real `/ai/exams/generate`, `/ai/exams/requests/{id}/approve`, `/ai/questions/approved` endpoints |
| Question-bank UI | None | No UI to view/manage approved questions |
| Admin console details | Page exists | Plan management per Blueprint not fleshed out |
| Usage dashboard integration | Shown in `/admin` | Not extended to workspace analytics page |
| PostgreSQL repositories (non-Groups) | None implemented | Workspaces, courses, access, learning, assessments, materials, ai_assistant, completion, enrollments, mfa, admin repos needed |
| RLS/tenant isolation live verification | Migration written, offline-rendered | No PostgreSQL server available; non-owner role tests not run |

### Pending Tasks

**Frontend (Person B):**
1. MFA enrollment and login-challenge screens
2. Completion rules configuration UI + student status view
3. Bulk enrollment CSV UI (preview → confirm → report)
4. AI question approval UI wired to backend
5. Question-bank management UI
6. Remaining admin console / analytics frontend work

**Backend/Database (Person A):**
1. PostgreSQL server provisioning
2. Apply `0002_r1_1_features` migration
3. Implement remaining PostgreSQL repositories
4. Wire repositories through `container.py`
5. RLS/tenant-isolation tests under non-owner role
6. Finish admin/usage/MFA backend requirements

**Shared:**
1. Playwright E2E tests
2. Browser-level verification
3. Regression tests for R1 features
4. Code review Person 1 ↔ Person 2
5. Integration testing
6. Staging deployment
7. Pilot testing

### Known Bugs and Limitations

- In-memory data seeded fresh on backend restart; no state survives restart
- Faculty/admin both map to Owner demo user (demo limitation, not a bug per se)
- AI Exam Generator and AI Tutor pages use demo state, not real backend API calls
- PostgreSQL repositories beyond Groups not implemented
- No live PostgreSQL/RLS verification possible without a server
- No Playwright E2E specs for R1.1 features
- No browser-level UI verification

### Testing and Verification Status

| Check | Result | Executed |
|-------|--------|----------|
| Backend pytest | 38 passed | ✅ Yes |
| Frontend TypeScript | Clean | ✅ Yes |
| ESLint | 0 errors | ✅ Yes |
| Production build | Success, 23 routes | ✅ Yes |
| Classroom API contract (live) | 25/25 checks | ✅ Yes |
| Migration offline render | Success | ✅ Yes |
| Live PostgreSQL RLS | Not run | ❌ No server |
| Browser-level UI verification | Not run | ❌ No |
| Playwright E2E | Not run | ❌ No specs |

### External Dependencies

| Dependency | Blocks | Locally doable meanwhile |
|-----------|--------|--------------------------|
| PostgreSQL server + credentials | RLS verification, PG repo testing | Migration code, repository code, integration test writing |
| KMS for MFA key | Production MFA key management | Env-based dev key (already implemented) |
| Real AI provider | Production AI quality | Mock provider (already implemented) |
| Email provider | Real invitations | Stubbed delivery |
| Staging infrastructure | Deployment | Local integration tests |
| Pilot users | Feedback | N/A |

---

## 5. DEVELOPMENT CONVENTIONS

### Feature Structure and Implementation

**Backend module pattern** (each module under `apps/api/app/modules/<name>/`):
- `models.py` — Dataclasses (domain records) + SQLAlchemy ORM models
- `repository.py` — Protocol definition (abstract base class)
- `schemas.py` — Pydantic request/response schemas
- `service.py` — Business logic service class
- `router.py` — FastAPI router with endpoints
- `__init__.py` — Exports

**Container wiring** (`container.py`):
- `build_container(settings, clock)` creates all services
- Repository is `InMemoryDemoRepository` (demo mode)
- Services receive repository + dependencies via constructor
- `MockLLMProvider` instantiated for AI services

**Route registration** (`main.py`):
- Tenant-scoped routers under `/api/v1/workspaces/{workspace_id}`
- Classrooms router under `/api/v1/workspaces/{workspace_id}/classrooms`
- System-level routers under `/api/v1` (identity, mfa, admin)

### Frontend-Backend Communication

- Frontend calls backend via `lib/api/client.ts` → `http://localhost:8000` (from `NEXT_PUBLIC_API_URL`)
- `credentials: "include"` sends the `lms_demo_session` cookie
- `ensureBackendSession(role)` bootstraps the demo session cookie via `/api/v1/demo/bootstrap?user_id={id}`
- Backend request bodies use snake_case (Pydantic); frontend TypeScript uses camelCase
- API error format: `{ error: { code, message, details?, request_id? } }`
- `downloadFile()` helper for CSV exports (blob download)

### API Conventions

- Tenant-scoped paths: `/api/v1/workspaces/{workspace_id}/...`
- Classrooms: `/api/v1/workspaces/{workspace_id}/classrooms` (+ `/{id}`, `/members`, `/members/bulk`, `/members/{user_id}`)
- MFA: `/api/v1/auth/mfa/{setup,verify,status,challenge,validate}`
- Admin: `/api/v1/admin/workspaces`, `/api/v1/admin/workspaces/{id}/suspend|reactivate`, `/api/v1/admin/audit-logs`
- Usage: `/api/v1/workspaces/{workspace_id}/usage`
- Permissions checked via `require_permission("member.read|manage|invite")` etc.
- Cross-workspace access returns 404 (not 403, to not leak existence)

### Database and Migration Conventions

- Alembic migrations in `apps/api/migrations/versions/`
- `0001_r1_core.py` — R1 core tables + RLS via `app.workspace_id`/`app.user_id` transaction settings
- `0002_r1_1_features.py` — R1.1 tables, composite tenant FKs, RLS policies, append-only audit trigger
- Every tenant table: `ENABLE ROW LEVEL SECURITY`, `FORCE ROW LEVEL SECURITY`, policy using `current_setting('app.workspace_id', true)`
- `mfa_secrets`: RLS by `current_setting('app.user_id', true)`
- `audit_logs`: append-only trigger (`prevent_audit_mutation`), SELECT by workspace, INSERT with `WITH CHECK (true)`
- Composite foreign keys: `(workspace_id, id)` and `(workspace_id, user_id)` referencing `memberships(workspace_id, user_id)`
- Offline render verified: `alembic upgrade head --sql`

### Testing Expectations

- Backend: `python -m pytest -q` in `apps/api/` (38 tests currently pass)
- Test fixtures: `FrozenClock`, `create_app(Settings(cors_origins=()), clock=clock)`, `TestClient`, `issue_session(client, user_id)`
- Demo constants: `apps/api/app/modules/demo/constants.py` (USER_OWNER, USER_STUDENT, USER_FACULTY, WORKSPACE_ALPHA, WORKSPACE_BETA, COURSE_FOUNDATIONS, etc.)
- Frontend: `tsc --noEmit` clean, ESLint 0 errors, `next build` success (23 routes)
- No Playwright E2E specs for R1.1 features yet

### Git Workflow and Collaboration Approach

- **Repository is NOT initialized as git** (no `.git` directory) — this is a known gap to address
- Recommended: `git init`, commit R1 baseline, tag `r1-baseline`; then commit R1.1 work, tag `r1-1-complete`
- Person A: backend/database work
- Person B: frontend work
- Shared: testing, review, staging

---

## 6. MY DEVELOPMENT PREFERENCES

Based on the conversation history:

1. **Inspect before modifying:** Always examine the existing code thoroughly before making claims or changes. Do not rely exclusively on previous reports or assumptions.

2. **Distinguish implementation states:** Implemented / Implemented and tested / Implemented but not integration-tested / Partially implemented / Not implemented / Blocked by external dependency. A passing test or existing file does not mean a feature is fully functional.

3. **Implement incrementally without unnecessary refactoring:** Do not redesign the application or propose unnecessary architectural changes. Preserve existing R1 functionality and architecture.

4. **Do not modify application code during reporting/inspection tasks:** This context transfer is a reporting task only.

5. **Clear, understandable explanations:** Explain technical terms briefly where necessary. Use actual file paths, API endpoints, test names, and migration names.

6. **Do not start R2 development:** R2 does not start until R1.1 is complete.

7. **Verification before marking complete:** Run backend tests (38 currently), frontend TypeScript/ESLint/build checks, exercise API against running uvicorn with cookie session, and only then mark a feature as anything better than "partially implemented."

---

## 7. IMPORTANT CONVERSATION CONTEXT

### Key Reasoning and Discussions

1. **R2 boundary is firm:** R2 does not start until R1.1 is complete. R2 adds payments, public catalog, certificates, paid plans. R3 adds settlement/payouts. No work should be done on R2 until R1.1 is done.

2. **R3 is feature-complete but not production-ready:** R3 completes the planned feature scope, but production readiness (PostgreSQL + RLS, real auth, S3, workers, backups, observability, load tests, Playwright critical journeys) is a separate track spanning R1.1 through launch.

3. **The "groups" vs "Classroom" naming decision:** Internal code uses "groups" (folder, models, repository, table names) while UI uses "Classroom". This was a deliberate decision to avoid DB churn and must be preserved.

4. **Faculty/admin → Owner demo user mapping:** In the demo seed, only the Owner role holds `member.manage` and `member.invite`. Both faculty and admin UI roles map to the Owner demo user ID. This is a documented demo limitation, not a bug.

5. **AI draft-until-approved rule:** Architectural rule #6. AI output (exams, summaries) is always a draft until faculty approves/publishes. Students cannot see drafts.

6. **Classroom membership ≠ course access:** Adding a user to a classroom does NOT grant them course content access. This is explicitly tested and must be preserved.

7. **PostgreSQL is blocked, not skipped:** The `0002_r1_1_features` migration is written and offline-render verified, but live PostgreSQL/RLS verification is blocked by lack of a server. Repository code beyond Groups needs to be implemented.

8. **No git repository exists:** The folder is not a git repository. Initialize git and tag R1 baseline before new work was a noted next step.

9. **38 backend tests is the current state:** 16 R1 tests + 9 classroom tests + 13 R1.1 feature tests. This is the green state to preserve.

10. **Frontend has 23 routes:** Build succeeds, TypeScript clean, ESLint 0 errors.

### What Was NOT Completed (Important for Next Session)

- MFA frontend screens (enrollment, QR/secret, OTP verification, recovery codes, login challenge)
- Completion rules UI (faculty config, student status)
- Bulk enrollment UI (CSV upload, preview, confirm, report)
- AI approval UI connected to real backend
- Question-bank UI
- Live PostgreSQL verification
- Playwright E2E tests
- Browser-level UI verification

---

## 8. TRANSITION INSTRUCTIONS

### The Next Repository

The next OpenCode session will clone a **new GitHub repository** containing the SAME Aula LMS application. This repository is an **updated continuation** of the partially completed R1.1 codebase, developed by another developer. The next session must:

1. **Understand this historical context** — read this document fully before writing code.
2. **Inspect the new repository independently** — do not assume the new repo matches this one exactly. The other developer may have implemented additional features, changed file structures, or modified architecture.
3. **Identify what the other developer has already implemented** — compare the new repo's actual state against the R1.1 completion status described in Section 4.
4. **Preserve existing work** — do not delete or rewrite features the other developer has completed.
5. **Avoid blindly reimplementing features** — check what exists before building.
6. **Continue from the actual state of the new repository** — use this document as context, but ground all decisions in the new repo's actual code.

### Recommended First Steps for the Next Session

1. Clone the new repository and explore its structure.
2. Run backend tests (`cd apps/api && python -m pytest -q`) to establish the green baseline.
3. Run frontend build/lint (`cd apps/web && npm run build && npm run lint`).
4. Compare the new repo against this context document to identify what R1.1 work is already done vs. still pending.
5. Begin with the recommended immediate next task: **wire the MFA frontend enrollment and login-challenge screens** to `/api/v1/auth/mfa/{setup,verify,status,challenge,validate}` (backend is complete and tested).
6. In parallel, Person A should bring up PostgreSQL and apply migrations so RLS verification can begin.

### What Must Not Be Modified Without Approval

- R1 modules and their 16 tests
- Approved R1.1 scope
- The modular-monolith architecture and stack (Next.js + FastAPI)
- Separation of membership/enrollment/access grants
- `AccessService` as the single learner-content access decision
- The AI draft-until-approved rule
- The internal `groups`/`Group*` naming compatibility decision
- `0001_r1_core.py` migration
- MFA security design (AES-256-GCM, argon2id, 10 recovery codes, single-use challenges, rate limiting)

### How to Verify Work

- Backend: `cd apps/api && python -m pytest -q` (expect 38+ tests passing)
- Frontend: `cd apps/web && npx tsc --noEmit && npm run lint && npm run build`
- API exercise: run uvicorn, use cookie session, hit endpoints directly
- Only mark a feature "complete" after: backend tests pass + frontend integrates + browser/manual check confirms end-to-end flow

---

**End of document.** This context transfer captures the complete accumulated understanding of the Aula LMS project from R1 through the current R1.1 state, suitable for handing off to a fresh OpenCode session.