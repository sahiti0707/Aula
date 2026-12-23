from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WorkspacePublic(BaseModel):
    id: str
    type: str
    name: str
    slug: str
    status: str
    owner_user_id: str
    timezone: str
    settings: dict
    branding: dict


class MemberPublic(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role_id: str
    role: str
    status: str
    external_id: str | None
    joined_at: datetime | None


class MembersResponse(BaseModel):
    items: list[MemberPublic]
    next_cursor: str | None = None


class MemberRoleUpdate(BaseModel):
    role: Literal["admin", "faculty", "student"]


class InvitationCreate(BaseModel):
    emails: list[str] = Field(min_length=1, max_length=25)
    role: Literal["admin", "faculty", "student"] = "student"

    @field_validator("emails")
    @classmethod
    def normalize_and_validate_emails(cls, value: list[str]) -> list[str]:
        normalized = [item.strip().lower() for item in value]
        if any(not item or len(item) > 254 or item.count("@") != 1 for item in normalized):
            raise ValueError("each email must be a simple, valid email address")
        if any(item.startswith("@") or item.endswith("@") for item in normalized):
            raise ValueError("each email must be a simple, valid email address")
        return normalized


class InvitationPublic(BaseModel):
    id: str
    email: str
    role_id: str
    role: str
    status: str
    expires_at: datetime
    delivery_status: str


class InvitationSkipped(BaseModel):
    email: str
    reason: str


class InvitationCreateResponse(BaseModel):
    created: list[InvitationPublic]
    skipped: list[InvitationSkipped]
    delivery: str = "stubbed_no_email_sent"
