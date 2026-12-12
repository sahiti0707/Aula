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

## Production launch gaps

The demo must not be interpreted as a production deployment. Before a real pilot, complete and verify:

- PostgreSQL 16 persistence, composite tenant foreign keys, and row-level security on every tenant table
- Opaque hashed server sessions, CSRF middleware, email verification, and rate limiting
- Generated OpenAPI TypeScript client and automated cross-tenant route tests
- S3-compatible private file storage and signed upload/download flows
- Transactional outbox, Celery workers, and provider adapters
- Database backups, point-in-time recovery, restore drill, observability, and load tests
- The five Playwright critical journeys from the source blueprint

## Release boundaries

R1 focuses on organization workflow, course delivery, assessments, and grading. R1.1 adds AI assistance, groups, approvals, and administration insights. R2 adds payments, public catalog, certificates, and commercial capabilities. Settlement and payouts remain configurable R3 work.
