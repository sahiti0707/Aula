from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import Response

from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.identity.models import SessionRecord, UserRecord
from app.modules.identity.repository import IdentityRepository
from app.modules.identity.schemas import DemoSessionResponse, UserPublic


class IdentityService:
    """Opaque demo sessions; deliberately not a password/OAuth implementation."""

    def __init__(
        self,
        repository: IdentityRepository,
        clock: Clock,
        *,
        default_demo_user_id: str,
        cookie_secure: bool = False,
    ) -> None:
        self.repository = repository
        self.clock = clock
        self.default_demo_user_id = default_demo_user_id
        self.cookie_secure = cookie_secure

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
