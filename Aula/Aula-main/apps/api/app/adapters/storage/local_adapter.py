from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.kernel.settings import Settings


def _utc_ts(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return int(value.timestamp())


def _safe_key(key: str) -> str:
    if not key or not key.strip():
        raise ValueError("Storage key is required.")
    if key.startswith("/") or key.startswith("\\"):
        raise ValueError("Storage key must not be absolute.")
    if "\\" in key:
        raise ValueError("Storage key contains invalid separators.")
    parts = key.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Storage key contains invalid path segments.")
    return key


class LocalStorageAdapter:
    def __init__(self, settings: Settings, base_url: str) -> None:
        self.settings = settings
        self.base_url = base_url.rstrip("/")
        self.root = Path(settings.local_storage_dir)

    def _sign(self, method: str, key: str, expires: int) -> str:
        message = f"{method.upper()}:{key}:{expires}".encode()
        secret = self.settings.secret_key.encode()
        return hmac.new(secret, message, hashlib.sha256).hexdigest()

    def verify_signature(self, method: str, key: str, expires: int, sig: str) -> bool:
        _safe_key(key)
        now = int(datetime.now(UTC).timestamp())
        if expires < now:
            return False
        expected = self._sign(method, key, expires)
        return hmac.compare_digest(expected, sig)

    def _object_path(self, key: str) -> Path:
        safe = _safe_key(key)
        root = self.root.resolve()
        path = (root / safe).resolve()
        if path != root and root not in path.parents:
            raise ValueError("Storage key resolves outside the storage root.")
        return path

    def _meta_path(self, key: str) -> Path:
        path = self._object_path(key)
        return path.with_name(path.name + ".meta.json")

    def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int, expires_at: datetime
    ) -> dict[str, Any]:
        safe = _safe_key(key)
        expires = _utc_ts(expires_at)
        sig = self._sign("PUT", safe, expires)
        url = f"{self.base_url}/api/v1/storage/local/{safe}?expires={expires}&sig={sig}"
        return {
            "url": url,
            "method": "PUT",
            "headers": {"Content-Type": content_type},
            "storage_key": safe,
        }

    def presign_download(self, *, key: str, expires_at: datetime) -> str:
        safe = _safe_key(key)
        expires = _utc_ts(expires_at)
        sig = self._sign("GET", safe, expires)
        return f"{self.base_url}/api/v1/storage/local/{safe}?expires={expires}&sig={sig}"

    def put_object(self, key: str, data: bytes, content_type: str | None = None) -> None:
        path = self._object_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        meta = {"content_type": content_type or "application/octet-stream"}
        self._meta_path(key).write_text(json.dumps(meta), encoding="utf-8")

    def get_object(self, key: str) -> bytes | None:
        path = self._object_path(key)
        if not path.exists() or not path.is_file():
            return None
        return path.read_bytes()

    def get_content_type(self, key: str) -> str:
        meta_path = self._meta_path(key)
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                value = meta.get("content_type")
                if isinstance(value, str) and value:
                    return value
            except Exception:
                pass
        return "application/octet-stream"
