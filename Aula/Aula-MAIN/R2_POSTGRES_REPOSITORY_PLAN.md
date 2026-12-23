# PostgreSQL Repository Implementation Plan & Status

Date: Mon Dec 21 2026
Scope: SQLAlchemy repository adapters for the existing R2 modules.

## 1. Findings: which modules can have SQL repositories

A repository can be implemented only when a module has (a) a repository Protocol, (b) SQLAlchemy ORM models, and (c) a migration table. Checking the codebase:

### Blocked — R2 modules with NO ORM models and NO migration tables
| Module | Protocol | ORM models | Migration table | Status |
|--------|----------|-----------|-----------------|--------|
| `commerce` | `CommerceRepository` | ❌ (only dataclass records) | ❌ | **Blocked** |
| `payments` | `PaymentRepository` | ❌ | ❌ | **Blocked** |
| `billing` | `BillingRepository` | ❌ | ❌ | **Blocked** |
| `catalog` | `CatalogRepository` | ❌ | ❌ | **Blocked** |
| `certificates` | `CertificateRepository` | ❌ | ❌ | **Blocked** |

`0001_r1_core` and `0002_r1_1_features` create no `orders`, `order_items`, `payments`, `refunds`, `webhook_events`, `products`, `plan_prices`, `subscriptions`, `invoices` or `certificates` tables. Implementing these repositories would require **new ORM models and new migrations** (and migration review), which is out of scope here and would be guessing at column definitions. Documented as blockers.

### Ready and implemented (models + migration + protocol exist)
| Module | Protocol | Adapter | Notes |
|--------|----------|---------|-------|
| `access` | `AccessRepository` | `PostgreSQLAccessRepository` | enrollments + access grants (incl. purchase grants) |
| `entitlements` | `EntitlementRepository` | `PostgreSQLEntitlementRepository` | effective features from subscription/plan/entitlements |
| `groups` | `GroupRepository` | `PostgreSQLGroupRepository` | pre-existing |

`access` and `entitlements` are the modules the R2 commerce/billing flows depend on (purchase grants, plan features), so they are the meaningful R2-supporting SQL work that can be done today.

## 2. What was implemented
- `apps/api/app/adapters/postgres/access_repository.py` — `PostgreSQLAccessRepository` implements every `AccessRepository` method: `transaction`, `find_access_grant`, `get_enrollment`, `create_enrollment`, `create_access_grant`, `find_purchase_grant`, `save_access_grant`. Every query filters by `workspace_id`, and primary-key lookups re-check `workspace_id`.
- `apps/api/app/adapters/postgres/entitlement_repository.py` — `PostgreSQLEntitlementRepository` implements `transaction` and `list_effective_features` (active subscription -> plan -> plan_entitlements -> features, with `used` from `usage_counters`).
- `apps/api/app/adapters/postgres/learning_repository.py` — `PostgreSQLLearningRepository` (`LearningRepository`): progress lookup/list, active-enrollment id, upsert by (user, lesson).
- `apps/api/app/adapters/postgres/completion_repository.py` — `PostgreSQLCompletionRepository` (`CompletionRepository`): get/upsert completion rule by (workspace, course).
- `apps/api/app/adapters/postgres/mfa_repository.py` — `PostgreSQLMFARepository` (`MFARepository`): get/upsert MFA secret by user.
- `apps/api/app/adapters/postgres/__init__.py` exports all adapters.
- `apps/api/tests/test_postgres_repositories.py` — protocol-conformance tests (no PostgreSQL required).

## 3. Known limitations of the SQL adapters (unverified without PostgreSQL)
- `AccessGrantRecord` has no `revoked_at`/`revoked_reason`, so `save_access_grant` updates `status` but cannot persist the ORM's revocation timestamp from the record.
- Each adapter keeps its own module-level transaction `ContextVar`, so a transaction started in one adapter does not join another adapter's transaction (the group adapter already behaves this way).
- No behaviour tests: queries, RLS enforcement, transaction/rollback, concurrency and JSONB round-tripping are **unverified**. Only conformance is tested.
- Migrations were **not** executed and RLS was **not** verified.

## 4. How the new repositories will be selected once PostgreSQL is connected
The current `container.build_container()` always constructs `InMemoryDemoRepository`. When PostgreSQL is connected:
1. `Settings.database_url` is already the seam; build an engine/session factory via `kernel.database.build_engine` / `build_session_factory`.
2. Selection should be configuration-driven (e.g. `demo_mode` true -> in-memory; otherwise PostgreSQL).
3. **Architectural consideration:** the PostgreSQL adapters need a per-request `RequestContext` (to set the RLS `app.workspace_id`/`app.user_id` transaction settings), but the container is currently built once at startup. So the repositories would be constructed per request (or the container made request-scoped), not at startup. This must be handled when the connection work happens.
4. Services are already written against Protocols, so swapping the adapter requires no service changes.

## 5. Test results
- `python -m pytest -q` (apps/api): **79 tests, 79 passed, 0 failed, 0 errors, 0 skipped**.

Implemented adapters (conformance-tested): access, admin, assessments, completion, courses, entitlements, groups, identity, learning, mfa, workspaces.
Remaining/blocked: materials (no migration table; MaterialAccess has no ORM model) and most of ai_assistant (only ai_summaries exists in migration 0002).
