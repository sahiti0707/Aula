from __future__ import annotations

import hashlib
import logging
import re
import secrets
from contextlib import nullcontext
from datetime import datetime, timedelta
from urllib.parse import urlencode

import httpx
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Response

from app.adapters.demo.auth_extension import ensure_auth_extension
from app.adapters.email import SMTPEmailProvider
from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.kernel.settings import Settings
from app.modules.identity.models import AuthTokenRecord, SessionRecord, UserRecord
from app.modules.identity.repository import IdentityRepository
from app.modules.identity.schemas import DemoSessionResponse, UserPublic

logger = logging.getLogger(__name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


class IdentityService:
    """Password, email verification, password reset and Google OAuth sessions."""

    def __init__(
        self,
        repository: IdentityRepository,
        clock: Clock,
        *,
        default_demo_user_id: str,
        cookie_secure: bool = False,
        email_provider=None,
        settings: Settings | None = None,
    ) -> None:
        self.repository = repository
        self.clock = clock
        self.default_demo_user_id = default_demo_user_id
        self.cookie_secure = cookie_secure
        self.settings = settings or Settings()
        self._settings_provided = settings is not None
        self._email_provider_provided = email_provider is not None
        self.email_provider = email_provider or SMTPEmailProvider(
            settings=self.settings, repository=repository
        )

    @staticmethod
    def user_public(user: UserRecord) -> UserPublic:
        return UserPublic(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            locale=user.locale,
            timezone=user.timezone,
        )

    def issue_demo_session(self, user_id: str | None = None) -> tuple[str, DemoSessionResponse]:
        selected_id = user_id or self.default_demo_user_id
        user = self.repository.get_user(selected_id)
        if user is None or user.status != "active":
            raise APIError(404, "not_found", "Demo user not found.")

        raw_token = secrets.token_urlsafe(32)
        now = self.clock.now()
        expires_at = now + timedelta(hours=12)
        session = SessionRecord(
            id=new_id(),
            user_id=user.id,
            token_hash=self.hash_token(raw_token),
            created_at=now,
            expires_at=expires_at,
        )
        self.repository.create_session(session)
        return raw_token, DemoSessionResponse(
            access_token=raw_token,
            expires_at=expires_at,
            user=self.user_public(user),
        )

    def authenticate(self, raw_token: str | None) -> UserRecord:
        if not raw_token:
            raise APIError(401, "unauthenticated", "A demo session is required.")
        session = self.repository.get_session_by_hash(self.hash_token(raw_token))
        now = self.clock.now()
        if session is None or session.revoked_at is not None or session.expires_at <= now:
            raise APIError(401, "session_expired", "The demo session is invalid or expired.")
        user = self.repository.get_user(session.user_id)
        if user is None or user.status != "active":
            raise APIError(401, "unauthenticated", "The session user is not active.")
        return user

    def authenticate_optional(self, raw_token: str | None) -> UserRecord | None:
        if not raw_token:
            return None
        try:
            return self.authenticate(raw_token)
        except APIError:
            return None

    def logout(self, raw_token: str | None) -> None:
        if not raw_token:
            return
        session = self.repository.get_session_by_hash(self.hash_token(raw_token))
        if session is not None and session.revoked_at is None:
            session.revoked_at = self.clock.now()
            self.repository.revoke_session(session)

    def set_cookie(self, response: Response, raw_token: str, expires_at: datetime) -> None:
        response.set_cookie(
            "lms_demo_session",
            raw_token,
            expires=expires_at,
            httponly=True,
            secure=self.cookie_secure,
            samesite="lax",
            path="/",
        )

    @staticmethod
    def hash_token(raw_token: str) -> bytes:
        return hashlib.sha256(raw_token.encode("utf-8")).digest()

    # --- password / email verification ---

    @staticmethod
    def _password_hasher() -> PasswordHasher:
        # argon2-cffi defaults to argon2id.
        return PasswordHasher()

    @staticmethod
    def _hash_auth_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @staticmethod
    def _validate_email(email: str) -> str:
        if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
            raise APIError(422, "validation_error", "A valid email address is required.")
        return email.strip().lower()

    @staticmethod
    def _validate_password(password: str) -> None:
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise APIError(
                422,
                "validation_error",
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.",
            )

    def _public_base_url(self) -> str:
        return (getattr(self.settings, "public_base_url", None) or "http://127.0.0.1:8000").rstrip("/")

    def _lookup_user_by_email(self, email: str) -> UserRecord | None:
        getter = getattr(self.repository, "get_user_by_email", None)
        if callable(getter):
            return getter(email)
        key = email.strip().lower()
        users = getattr(self.repository, "users", {})
        return next(
            (user for user in users.values() if user.email.strip().lower() == key), None
        )

    def _save_user(self, user: UserRecord) -> None:
        saver = getattr(self.repository, "save_user", None)
        if callable(saver):
            saver(user)
        else:
            self.repository.users[user.id] = user

    def _create_auth_token(
        self,
        user_id: str,
        purpose: str,
        expires_in: timedelta,
        metadata: dict | None = None,
        *,
        raw_token: str | None = None,
    ) -> str:
        raw_token = raw_token or secrets.token_urlsafe(32)
        record = AuthTokenRecord(
            id=new_id(),
            user_id=user_id,
            purpose=purpose,
            token_hash=self._hash_auth_token(raw_token),
            expires_at=self.clock.now() + expires_in,
            consumed_at=None,
            metadata=metadata or {},
        )
        creator = getattr(self.repository, "create_auth_token", None)
        if callable(creator):
            creator(record)
        else:
            self.repository._auth_tokens[record.id] = record
        return raw_token

    def _consume_auth_token(self, raw_token: str, purpose: str) -> AuthTokenRecord | None:
        token_hash = self._hash_auth_token(raw_token)
        consumer = getattr(self.repository, "consume_auth_token", None)
        if callable(consumer):
            return consumer(token_hash, purpose=purpose)
        getter = getattr(self.repository, "get_auth_token_by_hash", None)
        record = getter(token_hash, purpose=purpose) if callable(getter) else None
        if record is None:
            return None
        record.consumed_at = self.clock.now()
        return record

    def _send_email(self, *, to: str, template: str, data: dict) -> None:
        provider = self.email_provider or SMTPEmailProvider(
            settings=self.settings, repository=self.repository
        )
        try:
            provider.send(to=to, template=template, data=data)
        except Exception:
            # Local dev must not break user flows when mail delivery fails.
            logger.warning("Email delivery failed for template %s", template, exc_info=True)

    def _revoke_all_sessions(self, user_id: str) -> None:
        lock = getattr(self.repository, "_lock", None)
        with lock if lock is not None else nullcontext():
            now = self.clock.now()
            for session in list(self.repository.sessions.values()):
                if session.user_id == user_id and session.revoked_at is None:
                    session.revoked_at = now
                    self.repository.revoke_session(session)

    def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        locale: str = "en",
        timezone: str = "Asia/Kolkata",
    ) -> UserRecord:
        ensure_auth_extension(self.repository)
        normalized_email = self._validate_email(email)
        self._validate_password(password)
        if self._lookup_user_by_email(normalized_email) is not None:
            raise APIError(409, "email_taken", "An account with this email already exists.")

        user = UserRecord(
            id=new_id(),
            email=normalized_email,
            full_name=(full_name or "").strip() or normalized_email.split("@", 1)[0],
            status="active",
            locale=locale or "en",
            timezone=timezone or "Asia/Kolkata",
            email_verified_at=None,
            created_at=self.clock.now(),
            is_platform_admin=False,
            password_hash=self._password_hasher().hash(password),
        )
        self.repository.create_user(user)

        token = self._create_auth_token(user.id, "email_verification", timedelta(hours=24))
        link = f"{self._public_base_url()}/api/v1/auth/verify-email?token={token}"
        self._send_email(
            to=user.email,
            template="email_verification",
            data={"link": link, "url": link, "token": token, "user_id": user.id},
        )
        return user

    def verify_email(self, token: str) -> UserRecord:
        ensure_auth_extension(self.repository)
        if not token:
            raise APIError(400, "invalid_token", "The verification token is invalid or expired.")
        record = self._consume_auth_token(token, "email_verification")
        if record is None:
            raise APIError(400, "invalid_token", "The verification token is invalid or expired.")
        user = self.repository.get_user(record.user_id)
        if user is None:
            raise APIError(404, "not_found", "The account for this token no longer exists.")
        user.email_verified_at = self.clock.now()
        self._save_user(user)
        return user

    def login(self, *, email: str, password: str, response: Response) -> DemoSessionResponse:
        ensure_auth_extension(self.repository)
        normalized_email = self._validate_email(email)
        user = self._lookup_user_by_email(normalized_email)
        if user is None or not user.password_hash:
            raise APIError(401, "invalid_credentials", "Invalid email or password.")
        try:
            self._password_hasher().verify(user.password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError) as exc:
            raise APIError(401, "invalid_credentials", "Invalid email or password.") from exc
        if user.email_verified_at is None:
            raise APIError(
                403, "email_not_verified", "Verify your email address before signing in."
            )
        raw_token, session = self.issue_demo_session(user.id)
        self.set_cookie(response, raw_token, session.expires_at)
        return session

    def forgot_password(self, email: str) -> None:
        ensure_auth_extension(self.repository)
        normalized_email = email.strip().lower() if isinstance(email, str) else ""
        user = self._lookup_user_by_email(normalized_email)
        if user is None:
            return None
        token = self._create_auth_token(user.id, "password_reset", timedelta(hours=1))
        link = f"{self._public_base_url()}/api/v1/auth/reset-password?token={token}"
        self._send_email(
            to=user.email,
            template="password_reset",
            data={
                "link": link,
                "url": link,
                "reset_link": link,
                "token": token,
                "user_id": user.id,
            },
        )
        return None

    def reset_password(self, *, token: str, new_password: str) -> None:
        ensure_auth_extension(self.repository)
        self._validate_password(new_password)
        if not token:
            raise APIError(400, "invalid_token", "The password reset token is invalid or expired.")
        record = self._consume_auth_token(token, "password_reset")
        if record is None:
            raise APIError(400, "invalid_token", "The password reset token is invalid or expired.")
        user = self.repository.get_user(record.user_id)
        if user is None:
            raise APIError(404, "not_found", "The account for this token no longer exists.")
        user.password_hash = self._password_hasher().hash(new_password)
        self._save_user(user)
        self._revoke_all_sessions(user.id)
        return None

    # --- Google OAuth 2.0 ---

    def _oauth_redirect_uri(self) -> str:
        return f"{self._public_base_url()}/api/v1/auth/oauth/google/callback"

    def oauth_authorization_url(self, provider: str, state: str) -> str:
        ensure_auth_extension(self.repository)
        if provider != "google":
            raise APIError(400, "unsupported_provider", "Only Google OAuth 2.0 is supported.")
        client_id = getattr(self.settings, "oauth_google_client_id", None)
        if not client_id:
            raise APIError(503, "oauth_not_configured", "Google OAuth is not configured.")
        if not state:
            raise APIError(400, "invalid_state", "An OAuth state value is required.")
        self._create_auth_token(
            "",
            "oauth_state",
            timedelta(minutes=10),
            metadata={"provider": "google"},
            raw_token=state,
        )
        params = {
            "client_id": client_id,
            "redirect_uri": self._oauth_redirect_uri(),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def oauth_callback(
        self, provider: str, code: str, state: str, response: Response
    ) -> DemoSessionResponse:
        ensure_auth_extension(self.repository)
        if provider != "google":
            raise APIError(400, "unsupported_provider", "Only Google OAuth 2.0 is supported.")
        record = self._consume_auth_token(state, "oauth_state")
        if record is None or record.metadata.get("provider", "google") != "google":
            raise APIError(400, "invalid_state", "The OAuth state is invalid or expired.")
        if not code:
            raise APIError(400, "invalid_code", "An authorization code is required.")

        data = {
            "code": code,
            "client_id": getattr(self.settings, "oauth_google_client_id", None),
            "client_secret": getattr(self.settings, "oauth_google_client_secret", None),
            "redirect_uri": self._oauth_redirect_uri(),
            "grant_type": "authorization_code",
        }
        try:
            token_response = httpx.post(GOOGLE_TOKEN_URL, data=data, timeout=10)
            if token_response.status_code >= 400:
                raise APIError(502, "oauth_exchange_failed", "Google token exchange failed.")
            access_token = token_response.json().get("access_token")
            if not access_token:
                raise APIError(502, "oauth_exchange_failed", "Google did not return an access token.")
            userinfo_response = httpx.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10,
            )
            if userinfo_response.status_code >= 400:
                raise APIError(502, "oauth_userinfo_failed", "Google userinfo lookup failed.")
            profile = userinfo_response.json()
        except httpx.HTTPError as exc:
            raise APIError(502, "oauth_unavailable", "Google OAuth is currently unavailable.") from exc

        email = self._validate_email(profile.get("email") or "")
        now = self.clock.now()
        user = self._lookup_user_by_email(email)
        if user is None:
            user = UserRecord(
                id=new_id(),
                email=email,
                full_name=(profile.get("name") or "").strip() or email.split("@", 1)[0],
                status="active",
                locale="en",
                timezone="Asia/Kolkata",
                email_verified_at=now,
                created_at=now,
                is_platform_admin=False,
                # Random secret nobody knows: valid argon2id hash, unusable for login.
                password_hash=self._password_hasher().hash(secrets.token_urlsafe(48)),
            )
            self.repository.create_user(user)
        else:
            user.email_verified_at = user.email_verified_at or now
            if profile.get("name"):
                user.full_name = profile["name"]
            if not user.password_hash:
                user.password_hash = self._password_hasher().hash(secrets.token_urlsafe(48))
            self._save_user(user)

        raw_token, session = self.issue_demo_session(user.id)
        self.set_cookie(response, raw_token, session.expires_at)
        return session
