from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access.models import AccessGrantRecord, EnrollmentRecord
from app.modules.courses import CourseService
from app.modules.enrollments.repository import EnrollmentRepository
from app.modules.enrollments.schemas import (
    BulkEnrollmentConfirmRequest,
    BulkEnrollmentPreviewRequest,
    BulkEnrollmentPreviewResponse,
    BulkEnrollmentResult,
    BulkPreviewRow,
)
from app.modules.workspaces.models import InvitationRecord

PREVIEW_TTL_MINUTES = 15


@dataclass(slots=True)
class _PreviewState:
    token: str
    workspace_id: str
    user_id: str
    course_id: str
    expires_at: datetime
    rows: list[BulkPreviewRow] = field(default_factory=list)
    to_enroll: list[str] = field(default_factory=list)
    to_invite: list[str] = field(default_factory=list)


def _parse_emails(csv_text: str) -> list[tuple[int, str]]:
    """Return (row_number, email) pairs; ignores an optional header row."""
    parsed: list[tuple[int, str]] = []
    lines = [line for line in csv_text.replace("\r\n", "\n").split("\n") if line.strip()]
    for index, line in enumerate(lines, start=1):
        cell = line.split(",")[0].strip().strip('"')
        if not cell:
            continue
        if index == 1 and cell.lower() in {"email", "e-mail", "user", "user_id", "student"}:
            continue
        parsed.append((index, cell))
    return parsed


def _is_valid_email(value: str) -> bool:
    return (
        "@" in value
        and value.count("@") == 1
        and not value.startswith("@")
        and not value.endswith("@")
        and " " not in value
        and len(value) <= 254
    )


class EnrollmentService:
    def __init__(
        self,
        repository: EnrollmentRepository,
        courses: CourseService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.clock = clock
        self._previews: dict[str, _PreviewState] = {}

    def preview(
        self, context: RequestContext, course_id: str, payload: BulkEnrollmentPreviewRequest
    ) -> BulkEnrollmentPreviewResponse:
        if not context.can("course.manage"):
            raise APIError(403, "permission_denied", "You cannot manage enrollments.")
        self.courses.get_course(context, course_id)

        members = {
            member.email.lower(): member
            for member in self.repository.list_members(context.workspace_id)
            if member.status != "removed"
        }
        pending_invites = {
            invite.email.lower()
            for invite in self.repository.list_invitations(context.workspace_id)
            if invite.status == "pending"
        }

        rows: list[BulkPreviewRow] = []
        to_enroll: list[str] = []
        to_invite: list[str] = []
        seen: set[str] = set()
        for row_number, email in _parse_emails(payload.csv_text):
            normalized = email.lower()
            if not _is_valid_email(normalized):
                rows.append(BulkPreviewRow(row=row_number, email=email, status="invalid", reason="invalid_email"))
                continue
            if normalized in seen:
                rows.append(BulkPreviewRow(row=row_number, email=normalized, status="invalid", reason="duplicate_in_csv"))
                continue
            seen.add(normalized)
            member = members.get(normalized)
            if member is not None:
                existing = self.repository.get_enrollment(
                    context.workspace_id, course_id, member.user_id
                )
                if existing is not None:
                    rows.append(BulkPreviewRow(row=row_number, email=normalized, status="duplicate", reason="already_enrolled"))
                else:
                    to_enroll.append(member.user_id)
                    rows.append(BulkPreviewRow(row=row_number, email=normalized, status="enroll"))
            elif normalized in pending_invites:
                rows.append(BulkPreviewRow(row=row_number, email=normalized, status="duplicate", reason="invitation_already_pending"))
            else:
                to_invite.append(normalized)
                rows.append(BulkPreviewRow(row=row_number, email=normalized, status="invite"))

        now = self.clock.now()
        token = secrets.token_urlsafe(24)
        expires_at = now + timedelta(minutes=PREVIEW_TTL_MINUTES)
        self._previews[token] = _PreviewState(
            token=token,
            workspace_id=context.workspace_id,
            user_id=context.user_id,
            course_id=course_id,
            expires_at=expires_at,
            rows=rows,
            to_enroll=to_enroll,
            to_invite=to_invite,
        )
        return BulkEnrollmentPreviewResponse(
            preview_token=token,
            expires_at=expires_at,
            total_rows=len(rows),
            to_enroll=len(to_enroll),
            to_invite=len(to_invite),
            duplicates=sum(1 for row in rows if row.status == "duplicate"),
            invalid=sum(1 for row in rows if row.status == "invalid"),
            rows=rows,
        )

    def confirm(
        self, context: RequestContext, course_id: str, payload: BulkEnrollmentConfirmRequest
    ) -> BulkEnrollmentResult:
        if not context.can("course.manage"):
            raise APIError(403, "permission_denied", "You cannot manage enrollments.")
        self.courses.get_course(context, course_id)
        state = self._previews.pop(payload.preview_token, None)
        if state is None:
            raise APIError(404, "not_found", "The preview token is unknown or was already used.")
        if state.expires_at <= self.clock.now():
            raise APIError(410, "expired", "The preview expired; upload the CSV again.")
        if state.workspace_id != context.workspace_id:
            raise APIError(404, "not_found", "The preview token is unknown.")
        if state.user_id != context.user_id:
            raise APIError(403, "permission_denied", "The preview belongs to another user.")
        if state.course_id != course_id:
            raise APIError(404, "not_found", "The preview belongs to another course.")

        role = self.repository.get_role(context.workspace_id, "student")
        if role is None and state.to_invite:
            raise APIError(422, "validation_error", "The student role is not available.")

        enrolled = 0
        invited = 0
        now = self.clock.now()
        with self.repository.transaction():
            for user_id in state.to_enroll:
                enrollment = EnrollmentRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    course_id=course_id,
                    user_id=user_id,
                    status="active",
                    enrolled_at=now,
                )
                self.repository.create_enrollment(enrollment)
                self.repository.create_access_grant(
                    AccessGrantRecord(
                        id=new_id(),
                        workspace_id=context.workspace_id,
                        course_id=course_id,
                        user_id=user_id,
                        enrollment_id=enrollment.id,
                        source_type="assignment",
                        status="active",
                        starts_at=now,
                        expires_at=None,
                    )
                )
                enrolled += 1
            for email in state.to_invite:
                self.repository.create_invitation(
                    InvitationRecord(
                        id=new_id(),
                        workspace_id=context.workspace_id,
                        email=email,
                        role_id=role.id if role else "",
                        role="student",
                        status="pending",
                        expires_at=now + timedelta(days=7),
                        invited_by=context.user_id,
                        delivery_status="stubbed_no_email_sent",
                    )
                )
                invited += 1

        return BulkEnrollmentResult(
            enrolled=enrolled,
            invited=invited,
            skipped=sum(1 for row in state.rows if row.status in {"duplicate", "invalid"}),
            errors=[row for row in state.rows if row.status in {"duplicate", "invalid"}],
        )
