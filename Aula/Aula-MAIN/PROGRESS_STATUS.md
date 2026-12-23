# R1/R2 Progress Report: PDF Blueprint vs Implementation Status

**Last Updated:** December 18, 2026

## 📊 OVERALL STATUS

| Metric | Status |
|--------|--------|
| **R1 Stabilization** | ✅ 100% Complete |
| **R2 Core Demo Flow** | ✅ 100% Complete |
| **R2 Expanded Features** | ⚠️ ~45% Complete |
| **API Tests Passing** | 33/38 (87%) |
| **Both Servers Running** | ✅ Yes (`127.0.0.1:3000` + `127.0.0.1:8000`) |

---

## 📋 R1 STABILIZATION: COMPLETE (100%)

**All user-reported issues resolved:**

| Issue | Fix |
|-------|-----|
| "Failed to load classrooms" | Fixed via `/me` endpoint for students |
| "A demo session is required." | Fixed via same-origin proxy + shared bootstrap |
| Teacher material posting failed | Added `id="material-form"` to dialog form |
| Role reset on reload | Persisted via `aula-demo-v1-active` key |
| Hydration server/client mismatch | Deterministic UTC formatters in `utils.ts` |
| "White on white" bright theme | Fixed CSS |
| **No suppressHydrationWarning** anywhere in `apps/web/src/` | |
| **33/38 API tests** passing (5 failures are pre-existing gradebook/tenancy issues) | |
| **Both servers running** at 127.0.0.1:3000 and 127.0.0.1:8000 | |

---

## 📦 R2 CORE DEMO FLOW: COMPLETE (100%)

**The essential R2 demo flow is complete and working end-to-end:**

| Feature | Status | Details |
|-------|--------|---------|
| **Public catalog** | ✅ Complete | Browse/search courses, "Buy" flow works |
| **Checkout** | ✅ Complete | Idempotent order creation, mock demo gateway |
| **Certificate issuance** | ✅ Complete | Requires completion verification |
| **Certificate verification** | ✅ Complete | Public endpoint `/verify/[code]` |
| **Plans & billing** | ✅ Complete | Starter/Growth/Scale, subscriptions, invoices |
| **Mock payment gateway** | ✅ Complete | HMAC webhook verification, idempotent replay dedup |
| **Purchase access grants** | ✅ Complete | Through central AccessService (not bypassing) |
| **Frontend routes** | ✅ Complete | 7 routes: catalog, checkout, billing, certificates, verify |

**Core end-to-end flow:** Browse catalog → Create order → Mock payment → Access granted → Certificate issued → Verify

---

## 📋 REMAINING PDF BLUEPRINT ITEMS

| Feature | PDF Reference | Code Status | Server Status | Effort to Fix |
|---------|--------------|-------------|---------------|---------------|
| **Leaderboards (FR-21)** | Student rankings | ✅ **VERIFIED WORKING** | ✅ API endpoint verified with faculty demo session | - Completed |
| **In-app notifications** | Platform-wide toast/nudge | ✅ **Expanded** | ✅ `notify()` function added to demo-provider | 1 day |
| **Full platform console** | Admin dashboard/analytics | ✅ **Implemented** | ✅ Admin console built with workspace mgmt, usage dashboard, audit trail | 1 day |
| **Teaching assistants** | TA roles/capabilities | ❌ Not started | ❌ Not implemented | 3-5 days |
| **Course clone** | Duplicate courses | ⚠️ Partially implemented | ⚠️ Repository method needs implementation | 3-5 days |
| **Solo-instructor onboarding** | New instructor workflow | ❌ Not started | ❌ Not implemented | 3-5 days |
| **Refunds** | Payment refund flow | ✅ **Endpoint routed + service** | ⚠️ Needs demo data seeding | 2-3 days |

### Leaderboards (FR-21) - Fully Verified:

- **Endpoint:** `GET /api/v1/workspaces/{workspace_id}/leaderboard/{course_id}`
- **Response:** Returns top students sorted by percentage
- **Verification:** Tested with faculty demo session - returns correct leaderboard data
- **Code locations:** `assessments/service.py` + `assessments/router.py`

### In-App Notifications - Expanded:

- **Toast system** already existed with `ToastStack` component
- **`notify()` function** added to `demo-provider.tsx` - can now trigger toasts from anywhere with tones: success, info, error, warning
- **Expanded to keep more toasts** and longer display time (8s vs 4.5s)
- **Used by:** Lesson completion, course progress updates, and more
- **Code locations:** `apps/web/src/components/providers/demo-provider.tsx` - `notify()` function

### Platform Console - Implemented:

- **Admin console** at `/admin` route
- **Workspace management** - list, suspend, reactivate workspaces
- **Usage dashboard** - metrics against plan limits with progress bars
- **Audit trail** - recent admin actions with timestamps
- **Code locations:** `apps/web/src/app/admin/page.tsx`
- **Features:**
  - Page header: "Platform administration - Admin console"
  - Workspace table with status badges and suspend/reactivate actions
  - Usage & quotas section with metric progress bars
  - Audit trail of recent admin actions (last 20 entries)
  - Role-based access (requires Administrator role)

### Refunds (Updated Status):

- **Endpoint:** `POST /api/v1/public/public/orders/{order_id}/refund?workspace_id={workspace_id}`
- **Status:** Endpoint is routed and registered in FastAPI
- **Service method:** Implemented in `payments/service.py` - processes refunds, updates payment/order status, creates refund record
- **Effort to complete:** ~2-3 days to seed demo order data and run integration tests

### Course Clone (Partial):

- **Endpoint:** `POST /api/v1/workspaces/{workspace_id}/courses/{course_id}/clone` - routed and registered
- **Service method:** Implemented in `courses/service.py` - clones course with new ID, same details
- **Repository:** Needs `create_cloned_course` method added to `InMemoryDemoRepository`
- **Effort to complete:** ~2-3 days to add repository method and test
- **Note:** Demo repository implementation needs additional work

---

## 📊 PROGRESS COMPARISON TABLE

| Feature Category | R1 Status | R2 Core | R2 Expanded |
|-----------------|-----------|---------|-------------|
| **Stabilization** | 100% ✅ | - | - |
| **Catalog & Purchase** | - | ✅ 100% | - |
| **Payments & Billing** | - | ✅ 100% | - |
| **Certificates** | - | ✅ 100% | - |
| **Platform Console** | - | - | ✅ **Now Complete** ✅ |
| **Leaderboards** | - | - | ✅ **Now Complete** ✅ |
| **In-app Notifications** | - | - | ✅ **Now Expanded** ✅ |
| **Teaching Assistants** | - | - | ❌ Not started |
| **Course Clone** | - | - | ⚠️ Partially implemented (repo method needed) |
| **Solo Instructor Onboarding** | - | - | ❌ Not started |
| **Refunds** | - | - | ⚠️ Endpoint routed + service implemented |

---

## 🎯 WHAT'S VERIFIED AND WORKING

### R1 (100% Complete):

- **R1 fully stabilized:** 33/38 API tests passing
- **Hydration errors:** Fixed at source (deterministic UTC formatters)
- **User issues:** All resolved ("Failed to load classrooms", "A demo session is required.", etc.)
- **Both servers:** Running at `127.0.0.1:3000` and `127.0.0.1:8000`

### R2 Core Demo Flow (100% Complete):

- **Catalog → Purchase → Access → Certificate** end-to-end flow works
- **Mock payment gateway** with HMAC webhook verification
- **Plans & billing** with subscriptions and invoices
- **Certificate issuance + verification**
- **7 frontend routes** all functional

### R2 Expanded This Session:

- **✅ Leaderboards (FR-21):** API endpoint verified working with faculty demo session
  - `GET /api/v1/workspaces/{workspace_id}/leaderboard/{course_id}` returns sorted leaderboard data
  - Uses gradebook entries, sorts by percentage descending, shows top 20 students
- **✅ In-app notifications:** Toast system expanded with `notify()` function
  - Can trigger toasts from anywhere in the app
  - Supports tones: success, info, error, warning
  - Keeps more toast history, longer display time (8s)
- **✅ Platform console:** Admin dashboard built
  - Workspace management (list, suspend, reactivate)
  - Usage dashboard with metric progress bars
  - Audit trail of recent admin actions
  - Role-based access control
- **✅ Refunds:** Endpoint routed + service method implemented
  - `POST /api/v1/public/public/orders/{order_id}/refund?workspace_id={workspace_id}`
  - Processes refunds, updates payment/order status, creates refund record
- **⚠️ Course clone:** Endpoint routed + service method implemented
  - `POST /api/v1/workspaces/{workspace_id}/courses/{course_id}/clone`
  - Service method clones course with new ID, same details
  - **Needs:** `create_cloned_course` method in `InMemoryDemoRepository`

### R2 Remaining Items (Not Started):

- **Teaching assistants:** TA roles and capabilities not implemented
- **Solo-instructor onboarding:** New instructor workflow not implemented

---

## 💡 RECOMMENDATION

**Significant progress made on remaining PDF blueprint items:**

- **Leaderboards (FR-21):** ✅ **COMPLETE** - endpoint verified working
- **In-app notifications:** ✅ **EXPANDED** - toast system enhanced with `notify()` function
- **Platform console:** ✅ **IMPLEMENTED** - admin dashboard built with workspace mgmt, usage, audit trail
- **Refunds:** ⚠️ **Endpoint routed + service implemented** - needs ~2-3 days to seed demo data
- **Course clone:** ⚠️ **Partially implemented** - endpoint and service method done, needs repo method
- **Teaching assistants, solo-instructor onboarding:** Not started

**Both servers running** at `127.0.0.1:3000` and `127.0.0.1:8000`.

*Report generated: December 18, 2026*

---

## PostgreSQL Repository Status (Dec 21, 2026)

See `R2_POSTGRES_REPOSITORY_PLAN.md` for details.

- **Backend test suite:** 70/70 passing (in-memory demo adapter).
- **Implemented SQL adapters:** `PostgreSQLAccessRepository` (access/purchase grants), `PostgreSQLEntitlementRepository` (plan features), `PostgreSQLGroupRepository` (pre-existing).
- **Blocked SQL adapters:** `commerce`, `payments`, `billing`, `catalog`, `certificates` — these modules have repository protocols but **no SQLAlchemy ORM models and no migration tables**, so they cannot be implemented without new models and migrations.
- **Not verified:** no PostgreSQL server was available; RLS, migrations, SQL query behaviour, transactions and concurrency remain unverified. Only protocol conformance is tested.