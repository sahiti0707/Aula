from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CertificateRecord:
    id: str
    workspace_id: str
    course_id: str
    user_id: str
    learner_name: str
    course_title: str
    serial: str
    verification_code: str
    issued_at: datetime
    revoked_at: datetime | None = None
