# LMS R1 demo API

A runnable FastAPI vertical slice of the LMS R1 blueprint: workspace-scoped courses, learner progress, timed assessment attempts, versioned autosave, idempotent submission, objective grading, gradebook data, schedules, entitlements, and an invitation stub.

**This is a demo backend, not a production-ready LMS.** It uses process-local memory and intentionally supports demo-user impersonation. The PostgreSQL models and RLS migration are production-oriented seams, but the HTTP demo is not wired to PostgreSQL.

## Run

Requires Python 3.12.

```bash
cd apps/api
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 8000 --env-file .env
```

Use one Uvicorn worker for the demo. Multiple workers would have different in-memory state.

- Health: <http://localhost:8000/health>
- Interactive OpenAPI: <http://localhost:8000/docs>
- Schema: <http://localhost:8000/openapi.json>
- Bootstrap: <http://localhost:8000/api/v1/demo/bootstrap>

The default CORS origins are `localhost:3000` and `127.0.0.1:3000`. A same-origin Next.js `/api/*` proxy is the preferred integration path.

## Frontend bootstrap

Both `GET` and `POST /api/v1/demo/bootstrap` return the same coherent state. They issue a new demo session and set an `HttpOnly` cookie. The response also returns a bearer token for clients that do not use cookies.

```bash
curl -s -X POST http://localhost:8000/api/v1/demo/bootstrap
```

The response contains:

- active workspace and current user;
- published courses with modules, lessons, and the learner's progress;
- assessments without answer keys;
- fake workspace members;
- released baseline gradebook entry;
- upcoming sessions, with a not-yet-visible meeting URL hidden;
- effective plan features and usage;
- demo session, server time, and persistence metadata.

`POST /api/v1/demo/reset` recreates the original fixture and invalidates existing sessions. Both bootstrap and reset accept an optional `?user_id=<seeded-user-id>`.

### Seeded demo users

| User | Email | Seeded UUID | Workspace role |
|---|---|---|---|
| Sam Student (default) | `student@demo.test` | `00000000-0000-4000-8000-000000000103` | Student at Northstar |
| Morgan Owner | `owner@demo.test` | `00000000-0000-4000-8000-000000000101` | Owner at Northstar |
| Farah Faculty | `faculty@demo.test` | `00000000-0000-4000-8000-000000000102` | Faculty at Northstar |
| Aisha Verma | `aisha@demo.test` | `00000000-0000-4000-8000-000000000104` | Student without a course grant |
| Beta Student | `student@beta.test` | `00000000-0000-4000-8000-000000000201` | Student in the isolation-test tenant |

The complete id catalog is in `app/modules/demo/constants.py`.

To switch users:

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/demo-session \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"00000000-0000-4000-8000-000000000101"}'
```

Use the returned token as `Authorization: Bearer <token>`, or retain the `lms_demo_session` cookie.

## API map

Tenant routes use this prefix:

```text
/api/v1/workspaces/{workspace_id}
```

| Area | Routes |
|---|---|
| Session | `POST /api/v1/auth/demo-session`, `POST /api/v1/auth/logout`, `GET /api/v1/me` |
| Demo | `GET/POST /api/v1/demo/bootstrap`, `POST /api/v1/demo/reset` |
| Workspace | `GET /`, `GET /members`, `POST /invitations` |
| Courses | `GET /courses`, `GET /courses/{course_id}`, `GET /courses/{course_id}/sessions/upcoming` |
| Learning | `GET /me/courses`, `GET /courses/{course_id}/outline`, `GET /lessons/{lesson_id}/view`, `PUT /lessons/{lesson_id}/progress` |
| Assessments | `GET /question-types`, `GET /courses/{course_id}/assessments`, `GET /assessments/{assessment_id}/status` |
| Attempts | `POST /assessments/{assessment_id}/attempts`, `GET /attempts/{attempt_id}`, `PUT /attempts/{attempt_id}/answers/{attempt_question_id}`, `POST /attempts/{attempt_id}/submit`, `GET /attempts/{attempt_id}/result` |
| Grades | `GET /me/grades`, `GET /courses/{course_id}/gradebook` (staff) |
| Entitlements | `GET /entitlements/me` |

Errors use the blueprint envelope:

```json
{
  "error": {
    "code": "stale_version",
    "message": "The answer version is stale or skips a version.",
    "details": {"current_version": 1, "expected_version": 2},
    "request_id": "req_..."
  }
}
```

### Attempt example

Start with an idempotency key. Repeating the same start returns the original attempt. Starting while an attempt is open resumes it rather than consuming another attempt.

```bash
TOKEN='<token-from-bootstrap>'
BASE='http://localhost:8000/api/v1/workspaces/00000000-0000-4000-8000-000000000001'
ASSESSMENT='00000000-0000-4000-8000-000000004001'

curl -s -X POST "$BASE/assessments/$ASSESSMENT/attempts" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Idempotency-Key: frontend-attempt-001' \
  -H 'Content-Type: application/json' \
  -d '{"practice":false}'
```

Autosave uses a version **per attempt question**. The stored version starts at zero; the next request must supply exactly `current_version + 1`. Stale and skipped versions return `409 stale_version` without changing the saved answer.

```json
{
  "answer": {"selected_option_id": "option_b"},
  "version": 1
}
```

Other objective answer payloads are:

```json
{"selected_option_ids": ["option_a", "option_c"]}
```

```json
{"value": true}
```

The server computes `deadline_at = started_at + duration`, capped by `available_until`. At the exact deadline, reads/status/submit finalize the attempt lazily and late answer writes return `410 attempt_closed`. A worker sweeper is not needed for correctness in this slice and is not included. Submission is idempotent by attempt state: repeated calls return the same submission result.

Question and option order, body, points, and answer key are snapshotted at attempt start. Answer keys stay server-side and are never included in attempt responses.

## Layout and seams

```text
app/
  main.py                 # app factory and route composition
  container.py            # only place that constructs the demo adapter
  kernel/                # clock, request context, errors, settings, SQLAlchemy RLS session
  ports/                 # email, storage, LLM, payment interfaces
  adapters/demo/         # locked, process-local repository and deterministic fixture
  modules/
    identity/            # opaque demo sessions
    workspaces/          # tenant context, roles, members, invitation stub
    courses/             # course/module/lesson/schedule reads
    access/              # sole learner-content AccessService decision
    learning/            # progress and learner outlines
    assessments/         # snapshots, deadline, versions, grading, gradebook
    entitlements/        # effective demo plan features and limits
    demo/                # frontend bootstrap orchestrator
migrations/              # Alembic environment and initial PostgreSQL RLS schema
tests/                   # focused unit and API regression tests
```

Each module has a repository `Protocol`; services do not import the in-memory adapter. `Clock` is injectable, which makes exact-deadline behavior deterministic in tests. The adapter uses a reentrant lock around compound writes as the demo equivalent of a transaction.

## PostgreSQL / Alembic seam

`app/modules/*/models.py` contains SQLAlchemy 2 models using PostgreSQL UUID, JSONB, timestamps, tenant keys, and composite foreign keys. `migrations/versions/0001_r1_core.py` creates the corresponding R1 tables, workspace-first indexes, and `ENABLE` + `FORCE ROW LEVEL SECURITY` policies.

The intended request path for a future SQL repository is `kernel.database.tenant_session`, which sets transaction-local `app.workspace_id` and `app.user_id`. The application database role must be a non-owner without `BYPASSRLS`; migrations use a separate owner role.

```bash
export LMS_ALEMBIC_DATABASE_URL='postgresql+psycopg://lms_owner:change-me@localhost:5432/lms'
.venv/bin/alembic upgrade head

# Render PostgreSQL DDL without connecting:
.venv/bin/alembic upgrade head --sql
```

The migration has been offline-rendered in this workspace, but **not applied to a live PostgreSQL instance here**. The demo test suite exercises the in-memory adapter, not the SQL repository.

## Checks

```bash
.venv/bin/pytest
.venv/bin/ruff check app tests migrations
```

The tests cover objective grading, answer-key hiding, full submission and gradebook updates, idempotent start/submit, stale and skipped answer versions, exact-deadline lazy auto-submit, deadline capping, cross-tenant 404s, membership-versus-course access, lesson progress/reset, and invitation permissions/stubbing.

## Deliberate demo limits

- No password login, email verification, OAuth, real invitation delivery, CSRF tokens, or rate limiting.
- Demo session and reset endpoints must never be exposed as production authentication or administration APIs.
- In-memory changes disappear on restart and are not shared between processes.
- No SQL repository implementation, Celery sweeper/outbox, file uploads, manual grading route, payment/AI provider, or production observability/deployment configuration.
- Only the `latest` scoring behavior needed by the fixture is exercised; practice attempts are excluded from gradebook writes.
- Member invitation records are stubs with `delivery_status=stubbed_no_email_sent`; accepting an invitation is out of scope.
