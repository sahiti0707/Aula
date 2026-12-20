from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CamelModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    def public(self) -> dict:
        return self.model_dump(by_alias=True)


class CertificateIssueRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    course_id: str


class CertificatePublic(CamelModel):
    id: str
    course_id: str
    learner_name: str
    course_title: str
    serial: str
    verification_code: str
    issued_at: datetime
    revoked_at: datetime | None
    verification_url: str


class CertificateListResponse(BaseModel):
    items: list[CertificatePublic]


class VerificationPublic(CamelModel):
    valid: bool
    serial: str
    learner_name: str
    course_title: str
    workspace_name: str
    issued_at: datetime
    revoked_at: datetime | None
