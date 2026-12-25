from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app.adapters.demo.auth_extension import AuthDemoMixin, ensure_auth_extension
from app.adapters.demo.repository import InMemoryDemoRepository
from app.adapters.email import SMTPEmailProvider
from app.adapters.email import smtp_provider as smtp_module
from app.kernel.settings import Settings
from app.main import create_app
from app.modules.identity.models import AuthTokenRecord, UserRecord
from app.modules.identity.service import IdentityService

TOKEN_PATTERN = re.compile(r"token=([A-Za-z0-9_-]+)")


class FrozenClock:
    def __init__(self, current: datetime | None = None) -> None:
        # Start near real time so httpx does not discard session cookies as expired.
        self.current = current or datetime.now(UTC).replace(microsecond=0)

    def now(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> None:
        self.current += timedelta(**kwargs)


if issubclass(InMemoryDemoRepository, AuthDemoMixin):
    # The demo repository already mixes in AuthDemoMixin.
    AuthDemoRepository = InMemoryDemoRepository
else:
    class AuthDemoRepository(AuthDemoMixin, InMemoryDemoRepository):  # type: ignore[misc]
        """Standalone in-memory repository with the auth extension mixed in."""

        def __init__(self, clock: FrozenClock) -> None:
            super().__init__(clock)
            self._init_auth_extension()


class RecordingEmailProvider:
    def __init__(self, repository: AuthDemoMixin) -> None:
        self.repository = repository

    def send(self, *, to: str, template: str, data: dict) -> str:
        message_id = f"<{template}-{to}@aula.test>"
        self.repository.append_email_outbox(
            {
                "id": message_id,
                "to": to,
                "template": template,
                "subject": template,
                "body": data.get("link", ""),
                "data": dict(data),
            }
        )
        return message_id


def token_from_mail(message: dict) -> str:
    match = TOKEN_PATTERN.search(message.get("body", ""))
    assert match, f"No token link in email: {message}"
    return match.group(1)


@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        public_base_url="http://testserver",
        smtp_host="127.0.0.1",
        smtp_port=1,  # closed port: SMTPEmailProvider writes to the outbox
        oauth_google_client_id="aula-test-client-id",
        oauth_google_client_secret="aula-test-client-secret",
    )


@pytest.fixture
def auth_app(clock: FrozenClock, settings: Settings):
    app = create_app(settings, clock=clock)
    container = app.state.container
    ensure_auth_extension(container.repository)
    provider = SMTPEmailProvider(settings=settings, repository=container.repository)
    container.identity.settings = settings
    container.identity.email_provider = provider
    container.identity._settings_provided = True
    container.identity._email_provider_provided = True
    return app


@pytest.fixture
def client(auth_app) -> TestClient:
    with TestClient(auth_app) as test_client:
        yield test_client


@pytest.fixture
def repo(auth_app) -> AuthDemoMixin:
    return auth_app.state.container.repository


@pytest.fixture
def registered_user(client: TestClient, repo: AuthDemoMixin) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "learner@example.com",
            "password": "correct-horse-battery",
            "full_name": "Ada Learner",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_auth_demo_mixin_standalone(clock: FrozenClock) -> None:
    """Repository mixin works without any FastAPI container."""

    repo = AuthDemoRepository(clock)
    now = clock.now()
    user = UserRecord(
        id="user-1",
        email="Mixin@Example.com",
        full_name="Mixin User",
        status="active",
        locale="en",
        timezone="Asia/Kolkata",
        email_verified_at=None,
        created_at=now,
        password_hash="$argon2id$fake",
    )
    assert repo.create_user(user) is user
    assert repo.get_user_by_email("mixin@example.com") is user
    assert repo.get_user_by_email("  MIXIN@EXAMPLE.COM ") is user

    user.full_name = "Updated Name"
    repo.save_user(user)
    assert repo.get_user("user-1").full_name == "Updated Name"

    token = AuthTokenRecord(
        id="tok-1",
        user_id=user.id,
        purpose="email_verification",
        token_hash="a" * 64,
        expires_at=now + timedelta(hours=1),
    )
    repo.create_auth_token(token)
    assert repo.get_auth_token_by_hash("a" * 64, purpose="email_verification") is token
    assert repo.get_auth_token_by_hash("a" * 64, purpose="password_reset") is None
    consumed = repo.consume_auth_token("a" * 64, purpose="email_verification")
    assert consumed is token and consumed.consumed_at == now
    assert repo.get_auth_token_by_hash("a" * 64) is None
    assert repo.consume_auth_token("a" * 64) is None

    repo.append_email_outbox({"to": user.email, "body": "hello"})
    assert repo.list_email_outbox() == [{"to": user.email, "body": "hello"}]


def test_token_expiry_is_enforced(clock: FrozenClock) -> None:
    repo = AuthDemoRepository(clock)
    repo.create_auth_token(
        AuthTokenRecord(
            id="tok-expired",
            user_id="user-1",
            purpose="password_reset",
            token_hash="b" * 64,
            expires_at=clock.now() + timedelta(minutes=30),
        )
    )
    clock.advance(minutes=31)
    assert repo.get_auth_token_by_hash("b" * 64) is None
    assert repo.consume_auth_token("b" * 64) is None


def test_service_direct_with_mixin(clock: FrozenClock) -> None:
    repo = AuthDemoRepository(clock)
    provider = RecordingEmailProvider(repo)
    service = IdentityService(
        repo,
        clock,
        default_demo_user_id="unused",
        email_provider=provider,
        settings=Settings(public_base_url="http://local.test"),
    )
    user = service.register(email="direct@example.com", password="long-enough-pass", full_name="Direct")
    assert user.email_verified_at is None
    assert user.password_hash.startswith("$argon2id$")
    assert len(repo.list_email_outbox()) == 1
    token = token_from_mail(repo.list_email_outbox()[0])
    assert service.verify_email(token).email_verified_at == clock.now()
    assert service.authenticate_optional("bogus") is None


def test_register_uses_argon2id_and_sends_verification_link(
    client: TestClient, repo: AuthDemoMixin, registered_user: dict, clock: FrozenClock
) -> None:
    assert registered_user["email"] == "learner@example.com"
    assert registered_user["full_name"] == "Ada Learner"
    assert registered_user["locale"] == "en"
    assert registered_user["timezone"] == "Asia/Kolkata"

    user = repo.get_user_by_email("learner@example.com")
    assert user is not None
    assert user.password_hash.startswith("$argon2id$")
    assert "correct-horse-battery" not in user.password_hash
    assert user.email_verified_at is None
    assert user.status == "active"
    assert user.is_platform_admin is False

    messages = repo.list_email_outbox()
    assert len(messages) == 1
    mail = messages[0]
    assert mail["to"] == "learner@example.com"
    assert mail["template"] == "email_verification"
    assert "Verify your Aula email address" in mail["subject"]
    assert "http://testserver/api/v1/auth/verify-email?token=" in mail["body"]

    raw_token = token_from_mail(mail)
    stored_hashes = [record.token_hash for record in repo._auth_tokens.values()]
    assert raw_token not in stored_hashes
    import hashlib

    assert hashlib.sha256(raw_token.encode()).hexdigest() in stored_hashes
    record = next(iter(repo._auth_tokens.values()))
    assert record.purpose == "email_verification"
    assert record.expires_at == clock.now() + timedelta(hours=24)


def test_register_validation_and_duplicate_email(client: TestClient) -> None:
    assert client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "password123", "full_name": "Bad"},
    ).status_code == 422
    assert client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "short", "full_name": "Bad"},
    ).status_code == 422

    payload = {"email": "dup@example.com", "password": "password123", "full_name": "First"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    duplicate = client.post("/api/v1/auth/register", json={**payload, "email": "DUP@EXAMPLE.COM"})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "email_taken"


def test_login_rejects_wrong_password_and_unverified_email(
    client: TestClient, registered_user: dict
) -> None:
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    unverified = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "correct-horse-battery"},
    )
    assert unverified.status_code == 403
    assert unverified.json()["error"]["code"] == "email_not_verified"

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "correct-horse-battery"},
    )
    assert unknown.status_code == 401


def test_verify_email_login_and_session_cookie(
    client: TestClient, repo: AuthDemoMixin, registered_user: dict
) -> None:
    mail = repo.list_email_outbox()[0]
    token = token_from_mail(mail)

    verified = client.post("/api/v1/auth/verify-email", params={"token": token})
    assert verified.status_code == 200, verified.text
    assert verified.json()["user"]["email"] == "learner@example.com"
    assert repo.get_user_by_email("learner@example.com").email_verified_at is not None

    # Tokens are single use.
    assert client.post("/api/v1/auth/verify-email", params={"token": token}).status_code == 400
    assert client.post("/api/v1/auth/verify-email", params={"token": "made-up"}).status_code == 400

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200, login.text
    assert login.json()["token_type"] == "bearer"
    access_token = login.json()["access_token"]
    assert "lms_demo_session" in login.cookies

    # Cookie-based authentication on /me.
    me = client.get("/api/v1/me")
    assert me.status_code == 200, me.text
    assert me.json()["user"]["email"] == "learner@example.com"

    # Bearer authentication also works.
    bearer = client.get("/api/v1/me", headers={"Authorization": f"Bearer {access_token}"})
    assert bearer.status_code == 200

    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/me").status_code == 401


def test_forgot_and_reset_password_invalidates_old_sessions(
    client: TestClient, repo: AuthDemoMixin, clock: FrozenClock
) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "reset@example.com", "password": "original-password", "full_name": "Reset"},
    )
    token = token_from_mail(repo.list_email_outbox()[0])
    assert client.post("/api/v1/auth/verify-email", params={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "original-password"},
    )
    assert login.status_code == 200
    old_token = login.json()["access_token"]
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 200

    before = len(repo.list_email_outbox())
    assert client.post("/api/v1/auth/forgot-password", json={"email": "unknown@example.com"}).status_code == 200
    assert len(repo.list_email_outbox()) == before  # no user enumeration

    assert client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"}).status_code == 200
    messages = repo.list_email_outbox()
    assert len(messages) == before + 1
    reset_mail = messages[-1]
    assert reset_mail["template"] == "password_reset"
    assert "Reset your Aula password" in reset_mail["subject"]
    assert "http://testserver/api/v1/auth/reset-password?token=" in reset_mail["body"]
    reset_token = token_from_mail(reset_mail)
    reset_record = next(
        record for record in repo._auth_tokens.values() if record.purpose == "password_reset"
    )
    assert reset_record.expires_at == clock.now() + timedelta(hours=1)

    short = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "tiny"},
    )
    assert short.status_code == 422

    bad = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "bogus-reset-token", "new_password": "a-brand-new-password"},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "a-brand-new-password"},
    )
    assert ok.status_code == 200, ok.text

    # Old session revoked, old password rejected, new password works.
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 401
    assert client.post(
        "/api/v1/auth/login", json={"email": "reset@example.com", "password": "original-password"}
    ).status_code == 401
    replay = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "another-password-2"},
    )
    assert replay.status_code == 400
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "a-brand-new-password"},
    )
    assert new_login.status_code == 200
    assert client.get(
        "/api/v1/me", headers={"Authorization": f"Bearer {new_login.json()['access_token']}"}
    ).status_code == 200


def test_oauth_start_url_and_state_validation(
    client: TestClient, repo: AuthDemoMixin
) -> None:
    bad_provider = client.get("/api/v1/auth/oauth/github/start")
    assert bad_provider.status_code == 400

    start = client.get("/api/v1/auth/oauth/google/start")
    assert start.status_code == 200, start.text
    body = start.json()
    assert body["state"]
    parsed = urlparse(body["authorization_url"])
    assert parsed.scheme == "https"
    assert parsed.netloc == "accounts.google.com"
    assert parsed.path == "/o/oauth2/v2/auth"
    params = parse_qs(parsed.query)
    assert params["client_id"] == ["aula-test-client-id"]
    assert params["redirect_uri"] == ["http://testserver/api/v1/auth/oauth/google/callback"]
    assert params["scope"] == ["openid email profile"]
    assert params["response_type"] == ["code"]
    assert params["access_type"] == ["offline"]
    assert params["prompt"] == ["select_account"]
    assert params["state"] == [body["state"]]

    state_record = next(
        record for record in repo._auth_tokens.values() if record.purpose == "oauth_state"
    )
    import hashlib

    assert state_record.token_hash == hashlib.sha256(body["state"].encode()).hexdigest()
    assert state_record.consumed_at is None

    # Invalid state is rejected before any outbound Google request.
    invalid = client.get(
        "/api/v1/auth/oauth/google/callback",
        params={"code": "auth-code", "state": "not-the-state"},
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "invalid_state"


def test_oauth_start_requires_client_id() -> None:
    settings = Settings(public_base_url="http://testserver", oauth_google_client_id=None)
    app = create_app(settings, clock=FrozenClock())
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/auth/oauth/google/start")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "oauth_not_configured"


class _FakeHTTPResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self._payload


def test_oauth_callback_exchanges_code_and_creates_verified_user(
    client: TestClient, repo: AuthDemoMixin, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[str, dict]] = []

    def fake_post(url: str, **kwargs):
        calls.append((url, kwargs))
        return _FakeHTTPResponse({"access_token": "google-access-token"})

    def fake_get(url: str, **kwargs):
        calls.append((url, kwargs))
        return _FakeHTTPResponse(
            {"email": "oauth.user@example.com", "name": "OAuth User", "email_verified": True}
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", fake_get)

    start = client.get("/api/v1/auth/oauth/google/start")
    assert start.status_code == 200
    state = start.json()["state"]

    callback = client.get(
        "/api/v1/auth/oauth/google/callback",
        params={"code": "google-auth-code", "state": state},
    )
    assert callback.status_code == 200, callback.text
    assert callback.json()["user"]["email"] == "oauth.user@example.com"
    assert "lms_demo_session" in callback.cookies

    user = repo.get_user_by_email("oauth.user@example.com")
    assert user is not None
    assert user.email_verified_at is not None
    assert user.password_hash and user.password_hash.startswith("$argon2id$")
    assert client.get("/api/v1/me").json()["user"]["email"] == "oauth.user@example.com"

    assert calls[0][0] == "https://oauth2.googleapis.com/token"
    assert calls[0][1]["data"]["code"] == "google-auth-code"
    assert calls[1][0] == "https://www.googleapis.com/oauth2/v3/userinfo"
    assert calls[1][1]["headers"]["Authorization"] == "Bearer google-access-token"

    # State is single use.
    replay = client.get(
        "/api/v1/auth/oauth/google/callback",
        params={"code": "google-auth-code", "state": state},
    )
    assert replay.status_code == 400


def test_demo_session_still_works(client: TestClient) -> None:
    demo = client.post("/api/v1/auth/demo-session", json={})
    assert demo.status_code == 200, demo.text
    assert demo.json()["access_token"]
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {demo.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"]


def test_default_container_wiring_without_manual_setup(clock: FrozenClock, settings: Settings) -> None:
    """New endpoints equip the demo repository lazily."""

    app = create_app(settings, clock=clock)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/auth/register",
            json={"email": "wired@example.com", "password": "wired-password", "full_name": "Wired"},
        )
        assert response.status_code == 201, response.text
        outbox = app.state.container.repository.list_email_outbox()
        assert len(outbox) == 1
        assert "verify-email?token=" in outbox[0]["body"]


def test_smtp_provider_delivery_success_and_outbox_fallback(
    clock: FrozenClock, settings: Settings, repo: AuthDemoRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent: list = []

    class _FakeSMTP:
        def __init__(self, host: str, port: int, timeout: int = 3) -> None:
            assert host == settings.smtp_host
            assert port == settings.smtp_port
            assert timeout == 3

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def send_message(self, message):
            sent.append(message)

    monkeypatch.setattr(smtp_module.smtplib, "SMTP", _FakeSMTP)
    provider = SMTPEmailProvider(settings=settings, repository=repo)
    message_id = provider.send(
        to="smtp@example.com",
        template="email_verification",
        data={"link": "http://testserver/api/v1/auth/verify-email?token=abc"},
    )
    assert message_id.startswith("<") and "@aula.local>" in message_id
    assert len(sent) == 1
    assert sent[0]["To"] == "smtp@example.com"
    assert "Verify your Aula email address" in sent[0]["Subject"]
    assert "verify-email?token=abc" in sent[0].get_content()
    assert repo.list_email_outbox() == []

    # Delivery failure falls back to the repository outbox and never raises.
    def _broken_smtp(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(smtp_module.smtplib, "SMTP", _broken_smtp)
    message_id = provider.send(
        to="smtp@example.com",
        template="password_reset",
        data={"link": "http://testserver/api/v1/auth/reset-password?token=xyz"},
    )
    assert message_id.startswith("<")
    outbox = repo.list_email_outbox()
    assert len(outbox) == 1
    assert outbox[0]["template"] == "password_reset"
    assert "reset-password?token=xyz" in outbox[0]["body"]


def test_smtp_provider_file_outbox_fallback(
    settings: Settings, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "aula-email-outbox.jsonl"
    monkeypatch.setattr(smtp_module, "LOCAL_OUTBOX_PATH", target)
    monkeypatch.setattr(smtp_module, "_repository_from_app_state", lambda: None)

    def _broken_smtp(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(smtp_module.smtplib, "SMTP", _broken_smtp)
    provider = SMTPEmailProvider(settings=settings, repository=None)
    message_id = provider.send(
        to="file@example.com", template="email_verification", data={"link": "http://x/verify?token=t"}
    )
    assert message_id.startswith("<")
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["to"] == "file@example.com"
    assert entry["template"] == "email_verification"
    assert "verify?token=t" in entry["body"]
