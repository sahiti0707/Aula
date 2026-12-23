"""TOTP MFA: AES-256-GCM encrypted secrets, argon2id recovery codes, and
short-lived single-use login challenges with rate limiting and replay protection."""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import os
import secrets
import struct
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.kernel.clock import Clock
from app.kernel.errors import APIError
from app.modules.identity import IdentityService
from app.modules.mfa.models import MFASecretRecord
from app.modules.mfa.repository import MFARepository
from app.modules.mfa.schemas import (
    MFAChallengeResponse,
    MFAEnableResponse,
    MFASetupResponse,
    MFAStatusResponse,
    MFAValidateRequest,
    MFAVerifyRequest,
)

TOTP_PERIOD = 30
TOTP_DIGITS = 6
CHALLENGE_TTL_SECONDS = 300
RATE_LIMIT_WINDOW = timedelta(minutes=15)
RATE_LIMIT_MAX_FAILURES = 5
RECOVERY_CODE_COUNT = 10

_DEV_KEY = base64.b64encode(hashlib.sha256(b"aula-dev-mfa-key").digest()).decode()


def _encryption_key() -> tuple[bytes, str]:
    """Key-management seam: env-provided key now, KMS in production."""
    encoded = os.getenv("MFA_ENCRYPTION_KEY", _DEV_KEY)
    key_id = "env:default" if os.getenv("MFA_ENCRYPTION_KEY") else "env:dev-default"
    try:
        return base64.b64decode(encoded), key_id
    except Exception as exc:  # pragma: no cover - configuration error
        raise RuntimeError("MFA_ENCRYPTION_KEY must be base64-encoded") from exc


def _encrypt(secret: str) -> str:
    key, _ = _encryption_key()
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, secret.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("ascii")


def _decrypt(payload: str) -> str:
    key, _ = _encryption_key()
    raw = base64.b64decode(payload)
    return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode("utf-8")


def generate_totp(secret_b32: str, at: float | None = None, offset: int = 0) -> str:
    """RFC 6238 TOTP code for a base32 secret."""
    counter = int((at if at is not None else time.time()) // TOTP_PERIOD) + offset
    key = base64.b32decode(secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8))
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    pos = digest[-1] & 0x0F
    code = struct.unpack(">I", digest[pos : pos + 4])[0] & 0x7FFFFFFF
    return str(code % (10**TOTP_DIGITS)).zfill(TOTP_DIGITS)


def _totp_valid(secret_b32: str, code: str, at: float | None = None) -> bool:
    now = at if at is not None else time.time()
    return any(
        hmac.compare_digest(generate_totp(secret_b32, at=now, offset=offset), code)
        for offset in (-1, 0, 1)
    )


@dataclass(slots=True)
class _Challenge:
    user_id: str
    expires_at: datetime
    attempts: int = 0


class MFAService:
    def __init__(
        self, repository: MFARepository, identity: IdentityService, clock: Clock
    ) -> None:
        self.repository = repository
        self.identity = identity
        self.clock = clock
        self._challenges: dict[str, _Challenge] = {}
        self._failures: dict[str, list[datetime]] = {}

    # --- enrollment ---

    def setup(self, user_id: str, email: str) -> MFASetupResponse:
        secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")
        now = self.clock.now()
        existing = self.repository.get_mfa_secret(user_id)
        _, key_id = _encryption_key()
        self.repository.upsert_mfa_secret(
            MFASecretRecord(
                user_id=user_id,
                encrypted_secret=_encrypt(secret),
                encryption_key_id=key_id,
                recovery_codes=existing.recovery_codes if existing else [],
                recovery_codes_used=existing.recovery_codes_used if existing else [],
                verified_at=None,
                enabled_at=None,
                created_at=existing.created_at if existing else now,
            )
        )
        uri = (
            f"otpauth://totp/Aula:{email}?secret={secret}&issuer=Aula"
            f"&digits={TOTP_DIGITS}&period={TOTP_PERIOD}"
        )
        return MFASetupResponse(secret=secret, otpauth_uri=uri, qr_svg=self._qr_svg(uri))

    @staticmethod
    def _qr_svg(uri: str) -> str:
        try:
            import qrcode
            import qrcode.image.svg

            image = qrcode.make(uri, image_factory=qrcode.image.svg.SvgPathImage)
            buffer = io.BytesIO()
            image.save(buffer)
            return buffer.getvalue().decode("utf-8")
        except Exception:  # pragma: no cover - qrcode optional
            return ""

    def verify(self, user_id: str, payload: MFAVerifyRequest) -> MFAEnableResponse:
        record = self.repository.get_mfa_secret(user_id)
        if record is None:
            raise APIError(404, "not_found", "MFA setup has not been started.")
        if not _totp_valid(_decrypt(record.encrypted_secret), payload.code):
            raise APIError(401, "invalid_token", "The verification code is invalid.")

        hasher = PasswordHasher()
        recovery_codes = [secrets.token_hex(5) for _ in range(RECOVERY_CODE_COUNT)]
        record.recovery_codes = [hasher.hash(code) for code in recovery_codes]
        record.recovery_codes_used = []
        record.verified_at = self.clock.now()
        record.enabled_at = self.clock.now()
        with self.repository.transaction():
            self.repository.upsert_mfa_secret(record)
        return MFAEnableResponse(enabled=True, recovery_codes=recovery_codes)

    def status(self, user_id: str) -> MFAStatusResponse:
        record = self.repository.get_mfa_secret(user_id)
        return MFAStatusResponse(enabled=bool(record and record.enabled_at))

    # --- login challenge ---

    def challenge(self, user_id: str) -> MFAChallengeResponse:
        record = self.repository.get_mfa_secret(user_id)
        if record is None or record.enabled_at is None:
            raise APIError(404, "not_found", "MFA is not enabled for this user.")
        token = secrets.token_urlsafe(32)
        expires_at = self.clock.now() + timedelta(seconds=CHALLENGE_TTL_SECONDS)
        self._challenges[token] = _Challenge(user_id=user_id, expires_at=expires_at)
        return MFAChallengeResponse(challenge_token=token, expires_at=expires_at)

    def _check_rate_limit(self, user_id: str) -> None:
        now = self.clock.now()
        recent = [t for t in self._failures.get(user_id, []) if now - t < RATE_LIMIT_WINDOW]
        self._failures[user_id] = recent
        if len(recent) >= RATE_LIMIT_MAX_FAILURES:
            raise APIError(
                429, "rate_limited", "Too many failed MFA attempts. Try again later."
            )

    def _record_failure(self, user_id: str) -> None:
        self._failures.setdefault(user_id, []).append(self.clock.now())

    def validate(self, payload: MFAValidateRequest):
        challenge = self._challenges.get(payload.challenge_token)
        if challenge is None:
            raise APIError(404, "not_found", "The MFA challenge is unknown or already used.")
        if challenge.expires_at <= self.clock.now():
            self._challenges.pop(payload.challenge_token, None)
            raise APIError(410, "expired", "The MFA challenge expired.")

        self._check_rate_limit(challenge.user_id)
        record = self.repository.get_mfa_secret(challenge.user_id)
        if record is None:
            raise APIError(404, "not_found", "MFA is not configured.")

        ok = False
        if payload.code:
            ok = _totp_valid(_decrypt(record.encrypted_secret), payload.code)
        elif payload.recovery_code:
            ok = self._consume_recovery_code(record, payload.recovery_code)
        else:
            raise APIError(422, "validation_error", "Provide a TOTP code or a recovery code.")

        if not ok:
            challenge.attempts += 1
            self._record_failure(challenge.user_id)
            raise APIError(401, "invalid_token", "The MFA code is invalid.")

        # Single use: consume the challenge immediately on success.
        self._challenges.pop(payload.challenge_token, None)
        token, session = self.identity.issue_demo_session(user_id=challenge.user_id)
        return token, session

    def _consume_recovery_code(self, record: MFASecretRecord, code: str) -> bool:
        hasher = PasswordHasher()
        for index, stored in enumerate(record.recovery_codes):
            try:
                if hasher.verify(stored, code):
                    # Atomic single use under the repository lock/transaction.
                    with self.repository.transaction():
                        record.recovery_codes_used.append(record.recovery_codes.pop(index))
                        self.repository.upsert_mfa_secret(record)
                    return True
            except (VerifyMismatchError, VerificationError, InvalidHashError):
                continue
        return False
