from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class BulkEnrollmentPreviewRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=200_000)


class BulkPreviewRow(BaseModel):
    row: int
    email: str
    status: str
    reason: str | None = None


class BulkEnrollmentPreviewResponse(BaseModel):
    preview_token: str
    expires_at: datetime
    total_rows: int
    to_enroll: int
    to_invite: int
    duplicates: int
    invalid: int
    rows: list[BulkPreviewRow]


class BulkEnrollmentConfirmRequest(BaseModel):
    preview_token: str = Field(min_length=1)


class BulkEnrollmentResult(BaseModel):
    enrolled: int
    invited: int
    skipped: int
    errors: list[BulkPreviewRow]
