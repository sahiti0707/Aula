from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.postgres.runtime import PostgresRuntime
from app.container import build_container
from app.kernel.clock import Clock, SystemClock
from app.kernel.errors import install_error_handlers
from app.kernel.settings import Settings
from app.modules.admin.router import router as admin_router
from app.modules.ai_assistant.router import router as ai_assistant_router
from app.modules.announcements.router import router as announcements_router
from app.modules.assessments.router import router as assessments_router
from app.modules.billing.router import router as billing_router
from app.modules.catalog.router import router as catalog_router
from app.modules.certificates.router import router as certificates_router
from app.modules.commerce.router import router as commerce_router
from app.modules.completion.router import router as completion_router
from app.modules.courses.router import router as courses_router
from app.modules.demo.router import router as demo_router
from app.modules.discussions.router import router as discussions_router
from app.modules.enrollments.router import router as enrollments_router
from app.modules.entitlements.router import router as entitlements_router
from app.modules.groups.router import router as classrooms_router
from app.modules.identity.router import router as identity_router
from app.modules.learning.router import router as learning_router
from app.modules.materials.router import router as materials_router
from app.modules.mfa.router import router as mfa_router
from app.modules.onboarding.router import router as onboarding_router
from app.modules.payments.router import router as payments_router
from app.modules.storage.router import local_router as storage_local_router
from app.modules.storage.router import router as storage_router
from app.modules.teaching_assistants.router import router as teaching_assistants_router
from app.modules.workspaces.router import router as workspaces_router


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    clock = clock or SystemClock()
    postgres_runtime = (
        PostgresRuntime(settings, clock) if not settings.demo_mode else None
    )
    container = build_container(settings, clock, postgres_runtime=postgres_runtime)
    app = FastAPI(
        title="Aula LMS API",
        version="0.2.0",
        description=(
            "Workspace-scoped LMS API with real authentication, PostgreSQL RLS "
            "persistence, announcements, discussions, teaching assistants, "
            "solo-instructor onboarding, and S3/local signed file storage."
        ),
    )
    app.state.container = container
    app.state.settings = settings
    app.state.clock = clock
    app.state.postgres_runtime = postgres_runtime

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
            expose_headers=["X-Request-ID"],
        )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", f"req_{uuid4().hex[:20]}")
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    install_error_handlers(app)

    @app.get("/health", tags=["system"])
    def health(request: Request) -> dict:
        return {
            "status": "ok",
            "service": "aula-lms-api",
            "version": "0.2.0",
            "persistence": "postgresql_with_rls" if not settings.demo_mode else "in_memory_process_local",
            "authentication": "password_oauth_email_verification",
            "storage_backend": settings.storage_backend,
            "server_time": container.assessments.clock.now(),
        }

    # Global / auth routes
    app.include_router(identity_router, prefix="/api/v1")
    app.include_router(storage_local_router, prefix="/api/v1")
    app.include_router(onboarding_router, prefix="/api/v1/onboarding")
    app.include_router(mfa_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(demo_router, prefix="/api/v1")
    app.include_router(catalog_router, prefix="/api/v1/public")
    # commerce/payments routers already declare "/public/..." paths, so mount
    # them at /api/v1 (not /api/v1/public) to avoid a doubled "/public/public".
    app.include_router(commerce_router, prefix="/api/v1")
    app.include_router(payments_router, prefix="/api/v1")
    app.include_router(billing_router, prefix="/api/v1/workspaces/{workspace_id}")
    app.include_router(certificates_router, prefix="/api/v1/workspaces/{workspace_id}")
    tenant_prefix = "/api/v1/workspaces/{workspace_id}"
    app.include_router(workspaces_router, prefix=tenant_prefix)
    app.include_router(courses_router, prefix=tenant_prefix)
    app.include_router(learning_router, prefix=tenant_prefix)
    app.include_router(assessments_router, prefix=tenant_prefix)
    app.include_router(completion_router, prefix=tenant_prefix)
    app.include_router(enrollments_router, prefix=tenant_prefix)
    app.include_router(materials_router, prefix=tenant_prefix)
    app.include_router(classrooms_router, prefix=tenant_prefix + "/classrooms")
    app.include_router(ai_assistant_router, prefix=tenant_prefix)
    app.include_router(entitlements_router, prefix=tenant_prefix)
    app.include_router(announcements_router, prefix=tenant_prefix)
    app.include_router(discussions_router, prefix=tenant_prefix)
    app.include_router(teaching_assistants_router, prefix=tenant_prefix)
    app.include_router(storage_router, prefix=tenant_prefix)
    return app


app = create_app()
