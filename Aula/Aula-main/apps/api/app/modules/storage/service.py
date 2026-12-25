from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.adapters.storage.local_adapter import LocalStorageAdapter
from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.settings import Settings
from app.ports.providers import StoragePort

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/svg+xml",
    "application/pdf",
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/zip",
    "application/x-zip-compressed",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


def _sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    # Remove control chars and path-y characters.
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = name.replace("/", "_").replace("\\", "_")
    name = re.sub(r"\s+", " ", name).strip()
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name)
    name = name.strip(" .")
    if not name:
        name = "file"
    return name[:120]


class StorageService:
    def __init__(self, repository: Any, storage: StoragePort, clock: Clock, settings: Settings) -> None:
        self.repository = repository
        self.storage = storage
        self.clock = clock
        self.settings = settings

    def presign_upload(
        self,
        context: RequestContext,
        *,
        filename: str,
        content_type: str,
        size_bytes: int,
    ) -> dict[str, Any]:
        if not context.is_staff:
            # uploads are used by faculty/staff flows (materials). Keep conservative.
            raise APIError(403, "permission_denied", "Only staff can upload files.")
        if size_bytes < 1 or size_bytes > MAX_UPLOAD_BYTES:
            raise APIError(400, "invalid_request", "File size must be between 1 byte and 50 MB.")
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise APIError(400, "invalid_request", "Content type is not allowed.")

        safe_name = _sanitize_filename(filename)
        key = f"workspaces/{context.workspace_id}/materials/{uuid4().hex}_{safe_name}"
        expires_at = self.clock.now() + timedelta(minutes=15)
        result = self.storage.presign_upload(
            key=key,
            content_type=content_type,
            size_bytes=size_bytes,
            expires_at=expires_at,
        )
        # Ensure the contract includes the storage key and expose expiry for clients.
        if "storage_key" not in result:
            result["storage_key"] = key
        result["expires_at"] = expires_at
        return result

    def presign_download(self, context: RequestContext, *, key: str) -> dict[str, Any]:
        prefix = f"workspaces/{context.workspace_id}/"
        if not key.startswith(prefix):
            raise APIError(403, "permission_denied", "Cannot access storage key outside workspace.")
        # Basic traversal guard even for download presign.
        if ".." in key.split("/") or key.startswith("/") or "\\" in key:
            raise APIError(400, "invalid_request", "Invalid storage key.")
        expires_at = self.clock.now() + timedelta(minutes=15)
        url = self.storage.presign_download(key=key, expires_at=expires_at)
        return {"url": url, "storage_key": key, "expires_at": expires_at}

    def _require_local_adapter(self) -> LocalStorageAdapter:
        if not isinstance(self.storage, LocalStorageAdapter):
            raise APIError(404, "not_found", "Local storage endpoint is not available.")
        return self.storage

    def local_put(
        self,
        *,
        key: str,
        data: bytes,
        content_type: str | None,
        expires: int,
        sig: str,
    ) -> tuple[bytes, str]:
        adapter = self._require_local_adapter()
        try:
            if not adapter.verify_signature("PUT", key, expires, sig):
                raise APIError(403, "permission_denied", "Invalid or expired signature.")
        except ValueError as exc:
            raise APIError(400, "invalid_request", str(exc)) from exc
        if len(data) > MAX_UPLOAD_BYTES:
            raise APIError(400, "invalid_request", "File size exceeds limit.")
        adapter.put_object(key, data, content_type=content_type)
        return (b"", content_type or "application/octet-stream")

    def local_get(self, *, key: str, expires: int, sig: str) -> tuple[bytes, str]:
        adapter = self._require_local_adapter()
        try:
            if not adapter.verify_signature("GET", key, expires, sig):
                raise APIError(403, "permission_denied", "Invalid or expired signature.")
        except ValueError as exc:
            raise APIError(400, "invalid_request", str(exc)) from exc
        data = adapter.get_object(key)
        if data is None:
            raise APIError(404, "not_found", "Stored object not found.")
        return (data, adapter.get_content_type(key))
