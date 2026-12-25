from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapters.storage.local_adapter import LocalStorageAdapter
from app.adapters.storage.s3_adapter import S3StorageAdapter
from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container
from app.kernel.errors import install_error_handlers
from app.kernel.settings import Settings
from app.modules.storage.router import local_router, router as storage_router
from app.modules.storage.service import StorageService


class FixedClock:
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


class FakeContainer:
    def __init__(self, storage_service: StorageService) -> None:
        self.storage = storage_service


def make_context(*, workspace_id: str = "ws-1", role: str = "owner") -> RequestContext:
    return RequestContext(
        user_id="user-1",
        workspace_id=workspace_id,
        membership_id="mem-1",
        role=role,
        permissions=frozenset({"*"}),
    )


def build_app(service: StorageService, context: RequestContext) -> FastAPI:
    app = FastAPI()
    install_error_handlers(app)
    app.state.container = FakeContainer(service)
    app.dependency_overrides[get_container] = lambda: app.state.container

    # Override workspace_context dependency by mounting router with a dependency that returns our context.
    # The router depends on workspace_context; easiest is to override it at app level.
    from app.kernel import dependencies as deps

    app.dependency_overrides[deps.workspace_context] = lambda: context
    app.include_router(storage_router, prefix="/api/v1/workspaces/{workspace_id}")
    app.include_router(local_router, prefix="/api/v1")
    return app


def test_presign_upload_returns_signed_url_and_key_prefix(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    service = StorageService(repository=None, storage=adapter, clock=FixedClock(datetime(2026, 1, 1, tzinfo=UTC)), settings=settings)
    ctx = make_context(workspace_id="ws-123")
    app = build_app(service, ctx)
    client = TestClient(app)

    res = client.post(
        "/api/v1/workspaces/ws-123/storage/presign-upload",
        json={"filename": "My File.pdf", "content_type": "application/pdf", "size_bytes": 123},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["method"] == "PUT"
    assert body["storage_key"].startswith("workspaces/ws-123/materials/")
    assert body["storage_key"].endswith("_My File.pdf")
    assert "expires=" in body["url"]
    assert "&sig=" in body["url"]
    assert body["url"].startswith("http://testserver/api/v1/storage/local/workspaces/ws-123/materials/")
    assert body["headers"]["Content-Type"] == "application/pdf"


def test_signature_verification_tamper_and_expiry(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    key = "workspaces/ws-1/materials/abc_file.txt"
    expires = int((datetime.now(UTC) + timedelta(minutes=5)).timestamp())
    sig = adapter._sign("PUT", key, expires)  # noqa: SLF001 - test validates internal contract behavior

    assert adapter.verify_signature("PUT", key, expires, sig) is True
    assert adapter.verify_signature("PUT", key, expires, "bad" + sig[3:]) is False
    assert adapter.verify_signature("GET", key, expires, sig) is False

    expired = int((datetime.now(UTC) - timedelta(minutes=5)).timestamp())
    sig_expired = adapter._sign("PUT", key, expired)
    assert adapter.verify_signature("PUT", key, expired, sig_expired) is False


def test_local_put_then_get_round_trip_exact_bytes(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    service = StorageService(repository=None, storage=adapter, clock=FixedClock(datetime.now(UTC)), settings=settings)
    ctx = make_context(workspace_id="ws-1")
    app = build_app(service, ctx)
    client = TestClient(app)

    presign = client.post(
        "/api/v1/workspaces/ws-1/storage/presign-upload",
        json={"filename": "hello.txt", "content_type": "text/plain", "size_bytes": 5},
    ).json()
    put_url = presign["url"]
    # URL is absolute; TestClient needs path.
    put_path = put_url.replace("http://testserver", "")
    data = b"hello"
    put_res = client.put(put_path, content=data, headers={"Content-Type": "text/plain"})
    assert put_res.status_code == 200, put_res.text

    get_presign = client.get(
        "/api/v1/workspaces/ws-1/storage/presign-download",
        params={"key": presign["storage_key"]},
    )
    assert get_presign.status_code == 200
    get_path = get_presign.json()["url"].replace("http://testserver", "")
    get_res = client.get(get_path)
    assert get_res.status_code == 200
    assert get_res.content == data
    assert get_res.headers["content-type"].startswith("text/plain")


def test_path_traversal_rejected(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    with pytest.raises(ValueError):
        adapter.presign_upload(
            key="../evil.txt",
            content_type="text/plain",
            size_bytes=1,
            expires_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
    with pytest.raises(ValueError):
        adapter.presign_download(key="/abs/path.txt", expires_at=datetime(2026, 1, 1, tzinfo=UTC))
    with pytest.raises(ValueError):
        adapter.presign_download(key="workspaces/ws/..\\x.txt", expires_at=datetime(2026, 1, 1, tzinfo=UTC))


def test_oversize_and_disallowed_content_type_rejected(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    service = StorageService(repository=None, storage=adapter, clock=FixedClock(datetime(2026, 1, 1, tzinfo=UTC)), settings=settings)
    ctx = make_context(workspace_id="ws-1")
    app = build_app(service, ctx)
    client = TestClient(app)

    too_big = client.post(
        "/api/v1/workspaces/ws-1/storage/presign-upload",
        json={"filename": "big.pdf", "content_type": "application/pdf", "size_bytes": 50 * 1024 * 1024 + 1},
    )
    assert too_big.status_code == 400
    assert too_big.json()["error"]["code"] == "invalid_request"

    bad_type = client.post(
        "/api/v1/workspaces/ws-1/storage/presign-upload",
        json={"filename": "evil.exe", "content_type": "application/x-msdownload", "size_bytes": 123},
    )
    assert bad_type.status_code == 400
    assert bad_type.json()["error"]["code"] == "invalid_request"


def test_cross_workspace_download_key_rejected(tmp_path):
    settings = Settings(local_storage_dir=str(tmp_path), public_base_url="http://testserver", secret_key="secret")
    adapter = LocalStorageAdapter(settings, base_url=settings.public_base_url)
    service = StorageService(repository=None, storage=adapter, clock=FixedClock(datetime(2026, 1, 1, tzinfo=UTC)), settings=settings)
    ctx = make_context(workspace_id="ws-1")
    app = build_app(service, ctx)
    client = TestClient(app)

    res = client.get(
        "/api/v1/workspaces/ws-1/storage/presign-download",
        params={"key": "workspaces/ws-OTHER/materials/secret.pdf"},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "permission_denied"


def test_s3_adapter_constructs_and_calls_presign_methods(monkeypatch):
    calls: dict[str, object] = {}

    class FakeS3Client:
        def generate_presigned_post(self, **kwargs):
            calls["post"] = kwargs
            return {"url": "https://s3.example/upload", "fields": {"key": kwargs["Key"], "Content-Type": "text/plain"}}

        def generate_presigned_url(self, operation, Params=None, ExpiresIn=None):
            calls["url"] = {"operation": operation, "Params": Params, "ExpiresIn": ExpiresIn}
            return "https://s3.example/download"

    def fake_client(name, **kwargs):
        calls["client_name"] = name
        calls["client_kwargs"] = kwargs
        return FakeS3Client()

    monkeypatch.setattr("boto3.client", fake_client)

    settings = Settings(
        s3_bucket="my-bucket",
        s3_region="us-west-2",
        s3_endpoint_url="http://localhost:9000",
        s3_access_key_id="ak",
        s3_secret_access_key="sk",
        secret_key="secret",
    )
    adapter = S3StorageAdapter(settings)

    expires_at = datetime.now(UTC) + timedelta(minutes=10)
    upload = adapter.presign_upload(
        key="workspaces/ws-1/materials/file.txt",
        content_type="text/plain",
        size_bytes=12,
        expires_at=expires_at,
    )
    assert upload["method"] == "POST"
    assert upload["storage_key"] == "workspaces/ws-1/materials/file.txt"
    assert upload["url"] == "https://s3.example/upload"
    assert calls["client_name"] == "s3"
    assert calls["client_kwargs"]["region_name"] == "us-west-2"
    assert calls["client_kwargs"]["endpoint_url"] == "http://localhost:9000"
    post = calls["post"]
    assert post["Bucket"] == "my-bucket"
    assert post["Key"] == "workspaces/ws-1/materials/file.txt"

    download = adapter.presign_download(key="workspaces/ws-1/materials/file.txt", expires_at=expires_at)
    assert download == "https://s3.example/download"
    url_call = calls["url"]
    assert url_call["operation"] == "get_object"
    assert url_call["Params"] == {"Bucket": "my-bucket", "Key": "workspaces/ws-1/materials/file.txt"}
    assert isinstance(url_call["ExpiresIn"], int)
