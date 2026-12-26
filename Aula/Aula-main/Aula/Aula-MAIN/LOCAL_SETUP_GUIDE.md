# Aula LMS R1 — Local Development Setup Guide

## Overview
This guide gets you up and running with the Aula LMS R1 vertical slice locally.
- **Frontend**: Next.js 16 (App Router, Turbopack) on http://127.0.0.1:3000
- **Backend**: FastAPI modular monolith on http://127.0.0.1:8000
- **E2E tests**: Playwright + Chromium (installed via snap)
- **Persistence**: In-memory demo adapter (seeded fresh each server restart; no external DB needed for pilot)

---

## 1. Prerequisites
- Node.js >= 20 (recommended via nvm/asdf)
- Python >= 3.12
- PostgreSQL (optional — not required for R1 demo; in-memory adapter runs without it)
- Chromium (used by Playwright; already available via `/snap/bin/chromium` on this host)

---

## 2. Install Frontend Dependencies
```bash
cd apps/web
npm install   # installs deps including clsx, lucide-react, next, react, tailwindcss
```

---

## 3. Install Backend Dependencies
```bash
cd apps/api
python -m venv .venv
source .venv/bin/activate
pip install -r pyproject.toml  # installs fastapi, sqlalchemy, pydantic, uvicorn, alembic
```

---

## 4. Start the Backend (FastAPI)
```bash
cd apps/api
source .venv/bin/activate
# The demo adapter seeds in-memory data on startup; no DB migration needed for R1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- Health check: `curl http://127.0.0.1:8000/health` → `{"status":"ok","service":"lms-r1-demo-api","version":"0.1.0"}`
- Demo bootstrap: `curl http://127.0.0.1:8000/api/v1/demo/bootstrap`

---

## 5. Start the Frontend (Next.js)
```bash
cd apps/web
# Turbopack dev server
npm run dev   # defaults to http://127.0.0.1:3000
```
- Or with explicit host/port: `npm run dev -- --hostname 127.0.0.1 --port 3000`

---

## 6. Run the E2E Smoke Test Suite
```bash
# From the monorepo root
npm run test:e2e --workspace apps/web
# or directly:
cd apps/web
PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/snap/bin/chromium npx playwright test
```
- 4 tests cover the critical flows:
  1. Student dashboard + navigation
  2. Faculty role preview (role switching)
  3. Lesson completion → progress + next lesson
  4. Timed assessment start + autosave

---

## 7. Build for Production
```bash
npm run build --workspace apps/web   # compiles all 16 routes cleanly
npm run lint --workspace apps/web    # ESLint + TypeScript checks pass
```

---

## 8. Verify Backend Tests
```bash
cd apps/api
source .venv/bin/activate
python -m pytest -q   # 16 pytest tests pass
```

---

## 9. Directory Structure (key files)
```
apps/web/           # Next.js frontend
  package.json      # scripts: dev, build, lint, test:e2e
  next.config.ts    # Turbopack + CSS rules
  playwright.config.ts  # Playwright config (baseURL, headless, screenshot)
  tests/smoke.spec.ts   # 4 e2e smoke tests
  src/app/          # App Router routes (/, /courses, /assessments, /grades, etc.)
  src/components/providers/demo-provider.tsx  # Demo state hydration
  src/lib/demo-data.ts  # Deterministic demo courses/assessments/members/schedule
  src/lib/types.ts      # Shared TS types
  src/lib/utils.ts      # cn(), formatMinutes, getAllLessons, getLessonCount
  src/styles/           # Tailwind CSS (dashboard, courses, assessments, workspace, account, responsive)

apps/api/           # FastAPI backend
  pyproject.toml      # Project config, 16 pytest tests
  app/main.py         # FastAPI factory + composition root
  migrations/versions/0001_r1_core.py  # Alembic RLS migration
  tests/              # pytest suite
```

---

## 10. Notes on the Demo Adapter
- In-memory persistence: data is seeded fresh on each backend restart. No state survives a process restart.
- Tenant isolation is simulated via `workspace_id` in URLs and a second-tenant fixture in the demo adapter.
- Real RLS (Row Level Security) requires PostgreSQL — postponed to R2/R3.
- AI, payments, payouts, certificates are R2/R3 scope and intentionally stubbed/omitted.

---

## 11. Resume / Next Steps (from current state)
All R1 deliverables are green:
- ✅ Frontend: `npm run build` and `npm run lint` pass; all 16 routes prerender OK
- ✅ Backend: 16 pytest tests pass; `/health` and `/api/v1/demo/bootstrap` functional
- ✅ E2E: all 4 critical flows pass (dashboard, role switch, lesson completion, timed assessment)
- 📋 Write the "resume from here" note for the next agent (see below)
- 📋 Tag the repository state

---

## 12. Tag the Repository State
```bash
# From the monorepo root (lms/)
git tag -a r1-demo-2026-12-11 -m "R1 vertical slice — all flows green"
git push origin r1-demo-2026-12-11
```