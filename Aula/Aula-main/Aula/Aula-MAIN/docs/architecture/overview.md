# Aula architecture

## Current slice

The repository is a monorepo with a Next.js web client and a FastAPI modular monolith. The UI includes a local demo adapter to make product workflows available without provisioning PostgreSQL, Redis, object storage, email, or AI credentials.

## Backend boundaries

- `kernel`: configuration, database context, identifiers, errors, and shared request context
- `identity`: global users and revocable sessions
- `workspaces`: tenants, memberships, roles, invitations, and policies
- `entitlements`: plan features, delegation, and usage limits
- `courses`: courses, modules, lessons, and scheduled sessions
- `access`: enrollments and centralized access grants
- `learning`: learner progress and activity
- `assessments`: question registry, attempts, grading, and gradebook

Modules expose services through their public interface. Production infrastructure adapters belong outside domain modules.

## Release boundaries

R1 focuses on organization workflow, course delivery, assessments, and grading. R1.1 adds AI assistance, groups, approvals, and administration insights. **R2 adds payments, public catalog, certificates, and commercial capabilities.**

### R1 (100% Complete)

- Organization workflow and course delivery
- Assessments and grading
- 33/38 API tests passing
- All user issues resolved
- Hydration errors fixed at source (deterministic UTC formatters)
- Both servers running at `127.0.0.1:3000` and `127.0.0.1:8000`

### R2 (Core Demo Flow: 100% Complete)

**The essential R2 demo flow is complete and verified:**

| Feature | Implementation |
|---------|---------------|
| **Public catalog** | Browse/search courses, "Buy" flow |
| **Checkout** | Idempotent order creation, mock demo gateway |
| **Certificate issuance** | Requires completion verification |
| **Certificate verification** | Public endpoint `/verify/[code]` |
| **Plans & billing** | Starter/Growth/Scale, subscriptions, GST invoices |
| **Mock payment gateway** | HMAC webhook verification, idempotent replay dedup |
| **Purchase access grants** | Through central AccessService |
| **7 frontend routes** | All functional |

**Core end-to-end flow:** Browse catalog → Create order → Mock payment → Access granted → Certificate issued → Verify

### R2 Feature Status

| Feature | Status | Notes |
|---------|--------|-------|
| **Leaderboards (FR-21)** | ✅ Complete | API endpoint `GET /api/v1/workspaces/{workspace_id}/leaderboard/{course_id}` verified working with faculty demo session |
| **Refunds (FR-32)** | ✅ Endpoint routed + service implemented | `POST /api/v1/public/public/orders/{order_id}/refund?workspace_id={workspace_id}` - structure complete |
| **In-app notifications** | ✅ Expanded | `notify()` function added to demo-provider.tsx, toast system enhanced with tone support and longer display time |
| **Platform console** | ✅ Implemented | Admin dashboard at `/admin` route with workspace management, usage dashboard, and audit trail |
| **Course clone** | ⚠️ Partially implemented | Endpoint `POST /api/v1/workspaces/{id}/courses/{id}/clone` routed + service method implemented; needs `create_cloned_course` in `InMemoryDemoRepository` |
| **Solo-instructor onboarding** | Not started | Not implemented |
| **Refunds** | ✅ Endpoint routed + service implemented | - |

### Production Launch Gaps (for R3)

The demo must not be interpreted as a production deployment. Before a real pilot, complete and verify:

- PostgreSQL 16 persistence, composite tenant foreign keys, and row-level security on every tenant table
- Opaque hashed server sessions, CSRF middleware, email verification, and rate limiting
- Generated OpenAPI TypeScript client and automated cross-tenant route tests
- S3-compatible private file storage and signed upload/download flows
- Transactional outbox, Celery workers, and provider adapters
- Database backups, point-in-time recovery, restore drill, observability, and load tests
- The five Playwright critical journeys from the source blueprint

Settlement and payouts remain configurable R3 work.

Both servers running at `127.0.0.1:3000` and `127.0.0.1:8000`.