from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.modules.assessments.schemas import AssessmentSummary, GradebookEntryPublic
from app.modules.courses.schemas import CourseDetail, LiveSessionPublic
from app.modules.entitlements.schemas import EntitlementsResponse
from app.modules.identity.schemas import DemoSessionResponse, UserPublic
from app.modules.workspaces.schemas import MemberPublic, WorkspacePublic


class DemoMetadata(BaseModel):
    persistence: str = "in_memory_process_local"
    warning: str = "Demo data and demo impersonation only; not production authentication."
    reset_endpoint: str = "/api/v1/demo/reset"


class DemoBootstrapResponse(BaseModel):
    workspace: WorkspacePublic
    user: UserPublic
    courses: list[CourseDetail]
    assessments: list[AssessmentSummary]
    members: list[MemberPublic]
    grades: list[GradebookEntryPublic]
    schedule: list[LiveSessionPublic]
    entitlements: EntitlementsResponse
    session: DemoSessionResponse
    server_time: datetime
    demo: DemoMetadata = DemoMetadata()
