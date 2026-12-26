from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

from app.modules.certificates.models import CertificateRecord


class CertificateRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def list_certificates(self, workspace_id: str) -> list[CertificateRecord]: ...

    def find_certificate(
        self, workspace_id: str, course_id: str, user_id: str
    ) -> CertificateRecord | None: ...

    def get_certificate(self, workspace_id: str, certificate_id: str) -> CertificateRecord | None: ...

    def get_certificate_by_code(self, code: str) -> CertificateRecord | None: ...

    def create_certificate(self, certificate: CertificateRecord) -> None: ...

    def save_certificate(self, certificate: CertificateRecord) -> None: ...
