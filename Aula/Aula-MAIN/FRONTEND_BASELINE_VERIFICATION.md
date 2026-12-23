# Frontend Baseline Verification

**Repository:** `apps/web` (Next.js 16 App Router) in `Aula-MAIN`
**Date:** Mon Dec 21 2026
**Scope:** Inspection and verification only. No application source was modified.

> **Verification honesty note:** Static checks (TypeScript, ESLint, production build) were actually executed. **Browser testing was NOT performed** in this pass, so no workflow is claimed as browser-verified. Route "renders" below means "included in a successful production build", not "confirmed working in a browser". All workflow verification is inferred from code inspection.

---

## 1. Static check results

Dependencies: `node_modules` was already present (installed during a prior baseline task; 399 packages, 0 vulnerabilities). `npx` was run through `cmd` because the PowerShell npm shim is blocked by ExecutionPolicy.

| Check | Command | Result |
|-------|---------|--------|
| TypeScript | `npx tsc --noEmit` | **PASS** — exit 0, no diagnostics. (Earlier in the project a `LayoutProps` error existed in `layout.tsx`; it now passes because Next's generated types in `.next/types` are present after a build. A clean-clone run without a build may still show that error.) |
| ESLint | `npx eslint .` | **PASS with warnings** — exit 0, **0 errors, 46 warnings**. Warnings are unused vars, `no-img-element`, and one `react-hooks/exhaustive-deps`. |
| Production build | `npm run build` | **PASS** — exit 0, 33 routes generated. |

**Errors vs warnings:** 0 ESLint errors; 46 ESLint warnings; 0 TypeScript errors. Build clean.

Generated/temporary artifacts (reported separately, no source changed): `.next/` build output (gitignored) was created by the build. `node_modules/` and a root `package-lock.json` are install artifacts.

---

## 2. Complete route inventory

Legend: **API** = imports a real backend client (or provider function that calls the API). **Mock** = local demo state from `demo-provider` / `demo-data` / `localStorage`. **Verified** = browser workflow confirmed (none were). "Renders" = present in successful build.

| Route | Feature / module | Renders (build) | Calls real API | Mock/local state | Workflow verified | Known blockers |
|-------|------------------|-----------------|----------------|------------------|-------------------|----------------|
| `/` | Dashboard | ✓ | No | Yes (`useDemo`) | No | Fully demo state |
| `/admin` | Platform admin console | ✓ | Yes (`admin.ts`) | Role from demo | No | Endpoints match backend; requires Administrator role |
| `/analytics` | Analytics | ✓ | No | Yes (`useDemo`) | No | Demo state |
| `/assessments` | Assessment list | ✓ | No | Yes (`useDemo`) | No | Demo state; assessment creation is local |
| `/assessments/[assessmentId]/take` | Assessment runner | ✓ | No | Yes (`useDemo`) | No | Attempt/save/submit are local, not the backend attempt engine |
| `/ai/exam-generator` | AI exam generation | ✓ | No | Yes (`useDemo`) | No | Demo-state only (context doc confirms) |
| `/ai/summaries` | AI lesson summaries | ✓ | Yes (`summaries.ts`) | Role from demo | No | Endpoints match backend |
| `/ai/tutor` | AI tutor chat | ✓ | No | Yes (`useDemo`) | No | Demo-state replies |
| `/billing` | Plans & billing | ✓ | Yes (`billing.ts`) | Role from demo | No | `getPlans()` calls `/api/v1/public/plans` but backend is `/api/v1/workspaces/{id}/public/plans` |
| `/bulk-enrollment` | Bulk CSV enrollment | ✓ | No | Yes (`useDemo`) | No | UI does not call `/enrollments/bulk/preview|confirm` |
| `/calendar` | Calendar | ✓ | No | Yes (`useDemo`) | No | Demo state |
| `/catalog` | Public catalog | ✓ | Yes (`commerce.ts` → `/public/catalog`) | No | No | Endpoint matches; loading/error/empty states present |
| `/catalog/[courseId]` | Catalog detail | ✓ | Yes (`getCatalogCourse`) | No | No | Endpoint matches |
| `/certificates` | Certificates | ✓ | Yes (`certificates.ts`, `getCatalog`) | Role from demo | No | Certificates endpoints match; depends on demo surface |
| `/checkout/[courseId]` | Checkout | ✓ | Yes (`commerce.ts`) | No | No | Commerce endpoints path-mismatched; body `courseId` vs backend `course_id` |
| `/checkout/success` | Order confirmation | ✓ | Yes (`getOrder`) | No | No | `getOrder` path mismatched (`/public/orders` vs `/public/public/orders`) |
| `/classrooms` | Classrooms list | ✓ | Yes (provider → `classrooms.ts`) | Local cache in provider | No | Endpoints match |
| `/classrooms/[classroomId]` | Classroom roster | ✓ | Yes (provider) | Local cache | No | Endpoints match |
| `/completion-rules` | Completion rules | ✓ | No | Yes (`useDemo`) | No | UI does not call backend completion-rule endpoints |
| `/courses` | Course list | ✓ | No | Yes (`useDemo`) | No | Demo state |
| `/courses/[courseId]` | Course detail | ✓ | No | Yes (`useDemo`) | No | Demo state; module/lesson editing local |
| `/courses/[courseId]/learn/[lessonId]` | Lesson player | ✓ | No | Yes (`useDemo`) | No | Lesson completion is local, not `/lessons/{id}/progress` |
| `/grades` | Gradebook | ✓ | Partial (`downloadFile`, `listBackendCourses`) | Yes (`useDemo`) | No | Grade data is demo/hardcoded; only CSV export and course list hit backend |
| `/login` | Login | ✓ | **No** | Yes (`setRole`/`setWorkspaceId`) | No | No backend auth; password not validated; email→role mapping only |
| `/materials` | Materials | ✓ | No | Yes (`useDemo`) | No | Demo state; not `/materials` endpoints |
| `/mfa` | MFA | ✓ | Partial (raw `fetch`) | Some local state | No | Setup submit does not call `/mfa/setup`; bypasses API client |
| `/people` | Members | ✓ | No | Yes (`useDemo`) | No | Invite/update local, not `/members` or `/invitations` |
| `/settings` | Workspace settings | ✓ | No | Yes (`useDemo`) | No | Demo state |
| `/verify/[code]` | Certificate verification | ✓ | Yes (`verifyCertificate`) | No | No | Path mismatch + camelCase/snake_case field mismatch likely makes it always fail |
| `/_not-found` | Framework | ✓ | n/a | n/a | n/a | n/a |

---

## 3. API integration findings

Frontend paths were compared against the backend OpenAPI path dump.

**Confirmed endpoint mismatches (frontend path ≠ backend path):**
1. **Commerce checkout** — frontend `POST /api/v1/public/checkout`; backend `POST /api/v1/public/public/checkout` (the commerce router is mounted at `/api/v1/public` and its route is `/public/checkout`, producing a double `public`). Same for `GET /public/orders/{id}` and `POST /public/orders/{id}/demo-pay`.
2. **Billing plans** — frontend `GET /api/v1/public/plans`; backend `GET /api/v1/workspaces/{workspace_id}/public/plans`.
3. **Certificate verification** — frontend `GET /api/v1/public/certificates/verify/{code}`; backend `GET /api/v1/workspaces/{workspace_id}/public/certificates/verify/{code}`.

**Request/response schema mismatches:**
- `startCheckout` sends `{ courseId }`, but backend `CheckoutRequest` expects `course_id` (no camelCase alias defined).
- `/verify/[code]` consumes `CertificateVerification` with camelCase fields (`learnerName`, `courseTitle`, `workspaceName`, `issuedAt`, `revokedAt`); backend returns snake_case, so fields would be `undefined` even if the path were correct.

**Matching endpoints (good):** catalog list/detail (`/public/catalog`, `/public/catalog/{id}`), all classroom operations, admin workspaces/suspend/reactivate/audit-logs/usage, billing subscription/subscribe, certificate list/issue/revoke, AI summaries list/generate/update/publish, backend course list.

**Auth / workspace context:** `lib/api/client.ts` bootstraps the demo session cookie via `POST /api/v1/demo/bootstrap?user_id=...` (backend accepts `user_id` query) using a hardcoded `DEMO_USER_BY_ROLE` map (student/faculty/admin → fixed demo user IDs), and sends `credentials: "include"`. Workspace ID is a hardcoded constant (`NEXT_PUBLIC_WORKSPACE_ID` or a default UUID) rather than coming from the session.

**Missing error/loading/empty states:** Present on `/catalog` (loading + error + empty) and `/billing`/`/checkout` (loading + error). Not systematically audited on every page; demo pages are synchronous so N/A. The `/mfa` page and `/verify` rely on ad-hoc error handling.

**Forms that do not submit to real APIs:** login (local role switch), AI exam generator, AI tutor, materials, people/invites, completion rules, bulk enrollment, assessment runner, course creation/editing, lesson completion, settings.

---

## 4. Mock/demo implementation findings

`demo-provider.tsx` is the core of the demo model. Of its functions, **only classroom operations are API-backed** (`listClassrooms`, `createClassroom`, `updateClassroom`, `deleteClassroom`, `addClassroomMember`, `removeClassroomMember`, `bulkAddClassroomMembers`, `listClassroomMembers` → `lib/api/classrooms.ts`). Everything else is synchronous local state seeded from `lib/demo-data.ts` and persisted to `localStorage`:
- courses (`createCourse`, `publishCourse`, `addModule`, `addLesson`)
- assessments/answers/submission (`createAssessment`, `saveAnswer`, `submitAssessment`, `resetAttempt`)
- members (`inviteMembers`, `updateMember`)
- grading (`gradeSubmission`, `releaseGrades`)
- materials (`uploadMaterial`, `updateMaterial`, `deleteMaterial`)
- AI exam generation/approval and AI chat (`generateAIExam`, `approveAIExam`, `createAIChatSession`, `sendAIMessage`)
- lesson completion (`markLessonComplete`)

Consequently most of the LMS product surface in the UI is a client-side demo, not integrated with the FastAPI backend.

---

## 5. Browser testing results

**Not performed.** No browser was driven and no dev servers were run in this pass. Therefore:
- Login/demo bootstrap in the browser: **not verified**.
- Navigation and major workflows: **not verified**.
- Browser console/network errors: **not checked**.

What *is* verified at runtime on the frontend: the production build compiles all 33 routes. (Backend runtime behavior is separately covered by the 47 passing pytest tests.)

---

## 6. Critical blockers (ranked by severity)

1. **HIGH — Checkout/purchase flow is broken end-to-end.** Commerce paths are double-prefixed (`/public/public/...`) and the checkout body uses `courseId` instead of `course_id`. `/checkout/[courseId]` and `/checkout/success` cannot complete against the backend.
2. **HIGH — Most core LMS pages are not backend-integrated.** Dashboard, courses, course player, assessments/take, grades (data), people, materials, calendar, completion rules, bulk enrollment, AI exam generator, AI tutor all operate on local demo state. This is the largest functional gap between UI and backend.
3. **HIGH/MEDIUM — Billing page cannot load plans.** `getPlans()` targets a non-existent `/api/v1/public/plans`.
4. **MEDIUM/HIGH — Certificate verification page cannot succeed.** Wrong endpoint path and camelCase vs snake_case response fields.
5. **MEDIUM — Login is a mock.** No backend authentication; password is not validated; role/workspace are chosen by email mapping.
6. **MEDIUM — MFA page is partially stubbed.** `handleSetupSubmit` does not call `/mfa/setup`; the page uses raw `fetch` instead of the API client (no session bootstrap), so calls may run without the demo cookie.
7. **LOW/MEDIUM — Grades page mixes demo and API.** Grade data is demo/hardcoded; only CSV export and backend course list are real.

---

## 7. Recommended order of fixes

1. **Repair commerce integration:** align `commerce.ts` paths with the actual backend routes (either fix the double-prefix mount or the frontend paths), and send `course_id`; reconcile `OrderPublic` field casing between backend and `types.ts`.
2. **Fix `billing.ts` plans endpoint** to the workspace-scoped `/public/plans`.
3. **Fix certificate verification:** correct path and map snake_case → the camelCase `CertificateVerification` type.
4. **Decide the demo-vs-backend strategy for core pages** (dashboard, courses, assessments, grades, people, materials, calendar, AI, completion rules, bulk enrollment) and integrate incrementally, starting with the R1-critical learner flows (courses → lessons → assessments).
5. **Replace mock login** with the real demo-session/bootstrap flow and derive the workspace ID from the session.
6. **Wire the MFA setup flow** to `/mfa/setup` and route it through the shared API client.
7. **Align shared types** (`types.ts`) with backend Pydantic schemas, ideally via the generated OpenAPI client the architecture doc recommends.
8. **Add browser E2E coverage** (Playwright) for the critical journeys once servers are run.

---

## Remaining unverified areas
- **Browser-level rendering and interaction** of every route (not tested).
- **Actual runtime behavior of API-backed pages** (catalog, billing, certificates, checkout, verify, admin, classrooms) in a browser against a running backend (not tested).
- **Runtime schema compatibility** of most frontend types vs backend responses (inferred by inspection).
- **Loading/empty/error state coverage** on every page (only spot-checked).
- Backend PostgreSQL/RLS remains unverified (separate track).
