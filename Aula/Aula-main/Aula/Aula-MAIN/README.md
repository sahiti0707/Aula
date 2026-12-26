# Aula LMS

A multi-tenant learning platform built from the **LMS Platform — Technical Blueprint and Execution Plan**. Aula treats organizations and independent instructors as workspaces, with workspace-scoped membership, roles, courses, enrollment, assessments, and entitlements.

## Included in this build

- Responsive Next.js App Router web application with a complete demo workspace
- Faculty and student experiences, switchable from the profile menu
- Dashboard, course catalog, course player, lesson completion and progress
- Assessment runner with server-style deadline behavior, answer autosave states, and grading flows
- Gradebook, people management, calendar, and workspace settings
- FastAPI modular-monolith vertical slice under `apps/api`
- Local demo data; no external credentials required

This is an R1 development vertical slice, not a production launch. Payments, public commerce, payouts, certificates, and live AI providers are intentionally outside this iteration, matching the blueprint's release sequencing.

## Run the web app

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Run the API

See [`apps/api/README.md`](apps/api/README.md) for the backend setup and test commands. The web app currently ships with a local demo adapter so it remains useful without infrastructure.

## Project layout

```text
apps/
  web/       Next.js UI and demo application state
  api/       FastAPI services, domain modules, and tests
docs/        Architecture and implementation notes
infra/       Development and deployment configuration
```

## Core architectural rules

1. Every customer is a workspace; roles never cross workspace boundaries.
2. Authentication, authorization, entitlements, and course access are separate decisions.
3. Tenant APIs use `/api/v1/workspaces/{workspace_id}/...` paths.
4. Enrollment and content access are separate records and decisions.
5. Attempt deadlines are authoritative on the server; question snapshots protect historical attempts.
6. AI output is always a draft until reviewed and approved.
7. The Next.js app contains no domain backend; FastAPI owns business logic.

See [`docs/architecture/overview.md`](docs/architecture/overview.md) for implementation boundaries and production gaps.
