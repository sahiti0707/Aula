# R2 Frontend API Fix Report

**Scope:** Fix frontend↔backend contract mismatches for commerce checkout/order, public billing plans, and certificate verification.
**Date:** Mon Dec 21 2026
**Sources inspected:** `apps/web/src/lib/api/{commerce,billing,certificates,client}.ts`, `apps/web/src/lib/types.ts`, backend `commerce`, `payments`, `billing`, `certificates`, `catalog` routers/schemas/services, `kernel/dependencies.py`, `main.py`, and the live OpenAPI path table.

---

## Root causes

1. **Doubled `/public` path segment (commerce + payments).** `commerce_router` and `payments_router` already declare routes beginning with `/public/...` (`/public/checkout`, `/public/orders/{id}`, `/public/orders/{id}/demo-pay`, `/public/payments/webhook`, `/public/orders/{id}/refund`), but `main.py` mounted them at `/api/v1/public`, producing `/api/v1/public/public/...`. The sibling `catalog_router`, mounted at the same `/api/v1/public` prefix, declares `/catalog` (no extra `public`), which shows the intended convention. The doubling is an accidental routing-composition bug, not a design.
2. **Missing workspace context.** Commerce/payments endpoints depend on `workspace_context`, which takes `workspace_id` from the path or query (`kernel/dependencies.py:30`). These routes have no `{workspace_id}` path segment, so the caller must send `?workspace_id=`. The frontend sent none.
3. **Request field casing.** `startCheckout` sent `{ courseId }`; backend `CheckoutRequest` expects `course_id` (no alias).
4. **Response casing.** Backend `CamelModel.public()` uses `by_alias=True` but the models define no aliases, so responses are snake_case. Frontend types (`OrderPublic`, `PlanPublic`, `CertificateVerification`) are camelCase.
5. **Billing plans path.** Frontend called `/api/v1/public/plans`; the route is workspace-scoped: `/api/v1/workspaces/{workspace_id}/public/plans`.
6. **Certificate verification path.** Frontend called `/api/v1/public/certificates/verify/{code}`; the route is `/api/v1/workspaces/{workspace_id}/public/certificates/verify/{code}` (it is registered on the workspace-mounted router, not the unused `public_router`).

---

## Files modified

Backend:
- `apps/api/app/main.py` — mount `commerce_router` and `payments_router` at `/api/v1` instead of `/api/v1/public` (routers already carry `/public`).

Frontend:
- `apps/web/src/lib/api/commerce.ts` — `course_id` payload, `?workspace_id=` query, snake_case→camelCase order normalization.
- `apps/web/src/lib/api/billing.ts` — workspace-scoped plans URL + plan normalization.
- `apps/web/src/lib/api/certificates.ts` — workspace-scoped verify URL + verification normalization.

No migrations, no other modules, no demo-provider features, no auth changes.

---

## Before / after API contracts

### Commerce checkout
| | Before (frontend) | Backend (actual, pre-fix) | After |
|---|---|---|---|
| Method/path | `POST /api/v1/public/checkout` | `POST /api/v1/public/public/checkout` | `POST /api/v1/public/checkout?workspace_id={id}` |
| Body | `{ courseId }` | `{ course_id }` | `{ course_id }` |
| Headers | `Idempotency-Key` | `Idempotency-Key` (required), session | same |
| Response | assumed camelCase `OrderPublic` | snake_case order | normalized to camelCase |

### Order retrieval
| | Before | Backend (pre-fix) | After |
|---|---|---|---|
| Method/path | `GET /api/v1/public/orders/{id}` | `GET /api/v1/public/public/orders/{id}` | `GET /api/v1/public/orders/{id}?workspace_id={id}` |
| Auth | session | session + workspace | same |

### Demo payment
| | Before | Backend (pre-fix) | After |
|---|---|---|---|
| Method/path | `POST /api/v1/public/orders/{id}/demo-pay` | `POST /api/v1/public/public/orders/{id}/demo-pay` (payments router) | `POST /api/v1/public/orders/{id}/demo-pay?workspace_id={id}` |
| Response | `{ order: OrderPublic, eventId }` | `{ order: <snake_case>, eventId }` | `order` normalized |

### Public billing plans
| | Before | Backend | After |
|---|---|---|---|
| Method/path | `GET /api/v1/public/plans` (404) | `GET /api/v1/workspaces/{workspace_id}/public/plans` | matches backend |
| Response | camelCase `PlanPublic` | snake_case (`monthly_minor`, `annual_minor`, …) | normalized to `monthlyMinor`, `annualMinor` |

### Certificate verification
| | Before | Backend | After |
|---|---|---|---|
| Method/path | `GET /api/v1/public/certificates/verify/{code}` (404) | `GET /api/v1/workspaces/{workspace_id}/public/certificates/verify/{code}` | matches backend |
| Response | camelCase `CertificateVerification` | snake_case (`learner_name`, `course_title`, `workspace_name`, `issued_at`, `revoked_at`) | normalized to camelCase |

Post-fix OpenAPI path confirmation (local source):
`/api/v1/public/checkout`, `/api/v1/public/orders/{order_id}`, `/api/v1/public/orders/{order_id}/demo-pay`, `/api/v1/workspaces/{workspace_id}/public/plans`, `/api/v1/workspaces/{workspace_id}/public/certificates/verify/{code}`.

---

## Tests and exact results

| Check | Command | Result |
|-------|---------|--------|
| Backend suite | `cd apps/api && python -m pytest -q` | **47 passed, 0 failed, 0 errors, 0 skipped** |
| TypeScript | `cd apps/web && npx tsc --noEmit` | **exit 0**, 0 errors |
| ESLint | `cd apps/web && npx eslint .` | **exit 0**, 0 errors, 46 warnings |
| Production build | `cd apps/web && npm run build` | **exit 0**, 33 routes |

**Frontend unit tests:** none added. `apps/web/package.json` has no unit-test runner (no vitest/jest); the only test script is `test:e2e` (Playwright), which requires running servers. There is therefore no appropriate setup for focused API-client unit tests.

**API-level integration checks** (TestClient against the local source, `PYTHONPATH=apps/api`):
- `GET /api/v1/public/catalog` → **200**, 2 items.
- `GET /api/v1/workspaces/{ws}/public/plans` → **200**, 3 items; raw keys confirmed snake_case (`monthly_minor`, `annual_minor`, …), validating the need for normalization.
- `POST /api/v1/public/checkout?workspace_id=...` with `{ course_id }` + `Idempotency-Key` → passed routing, body and workspace validation, then failed inside the backend at `'dict' object has no attribute 'find_order_by_idempotency'`.
- Order retrieval, demo payment, and certificate verification **could not complete** for the same backend reason (see below).

---

## Remaining integration gaps (not fixed — backend, out of scope)

- **Demo adapter/container wiring:** `container.py` passes plain dicts (`repository.commerce`, `repository.certificates`, `repository.billing`, `repository.payments`, …) to services that expect repository objects with methods. This makes checkout, order status, demo-pay, refund, certificate list/issue/revoke/verify and subscription fail at runtime (`AttributeError`). It is a backend defect independent of the frontend contract.
- **Un-normalized responses (outside this task's scope):** `getSubscription`/`subscribe` (billing) and certificate list/issue/revoke still return snake_case into camelCase frontend types.
- **Workspace context semantics:** `?workspace_id=` satisfies `workspace_context`, but a non-member public buyer could be rejected by `resolve_context`; the demo uses a member session, so this is unverified for anonymous purchasers.
- **Browser/E2E:** not performed. The corrected flows were verified at the route/contract level, not in a browser.

---

## Summary

- Path composition, workspace context, request field and response casing were all corrected for the three target areas; the served route table now matches the frontend.
- All static checks and the full backend suite pass.
- End-to-end commerce/order/certificate runtime verification remains blocked by pre-existing backend repository-wiring defects, which are reported above and were deliberately not modified.
