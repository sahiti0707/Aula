"""SMTP email adapter with a local-dev outbox fallback."""

from __future__ import annotations

import json
import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.kernel.settings import Settings

LOCAL_OUTBOX_PATH = Path("/tmp/opencode/aula-email-outbox.jsonl")


def _repository_from_app_state() -> Any:
    try:
        from app.main import app
    except Exception:
        return None
    return getattr(getattr(app.state, "container", None), "repository", None)


class SMTPEmailProvider:
    """Deliver transactional mail over SMTP; never fail local dev on delivery errors."""

    def __init__(self, settings: Settings | None = None, repository: Any = None) -> None:
        self.settings = settings or Settings()
        self.repository = repository

    @staticmethod
    def _render(template: str, data: dict[str, Any]) -> tuple[str, str]:
        link = data.get("link") or data.get("url") or data.get("verification_link") or data.get("reset_link") or ""
        if template == "email_verification":
            subject = "Verify your Aula email address"
            body = (
                "Welcome to Aula!\n\n"
                "Verify your email address by opening this link:\n"
                f"{link}\n\n"
                "This link expires in 24 hours. If you did not create an account, ignore this email.\n"
            )
        elif template == "password_reset":
            subject = "Reset your Aula password"
            body = (
                "A password reset was requested for your Aula account.\n\n"
                "Choose a new password by opening this link:\n"
                f"{link}\n\n"
                "This link expires in 1 hour. If you did not request it, ignore this email.\n"
            )
        else:
            subject = "Aula notification"
            body = f"{template}\n\n{link}\n".strip() + "\n"
        return subject, body

    def send(self, *, to: str, template: str, data: dict[str, Any]) -> str:
        message_id = f"<{uuid4().hex}@aula.local>"
        subject, body = self._render(template, data)
        message = EmailMessage()
        message["From"] = self.settings.email_from
        message["To"] = to
        message["Subject"] = subject
        message["Message-ID"] = message_id
        message.set_content(body)

        try:
            with smtplib.SMTP(
                self.settings.smtp_host, self.settings.smtp_port, timeout=3
            ) as smtp:
                if self.settings.smtp_use_tls:
                    smtp.starttls()
                if self.settings.smtp_user and self.settings.smtp_password:
                    smtp.login(self.settings.smtp_user, self.settings.smtp_password)
                smtp.send_message(message)
        except Exception:
            self._write_outbox(
                {
                    "id": message_id,
                    "to": to,
                    "from": self.settings.email_from,
                    "template": template,
                    "subject": subject,
                    "body": body,
                    "data": dict(data),
                    "created_at": datetime.now(UTC).isoformat(),
                }
            )
        return message_id

    def _write_outbox(self, entry: dict[str, Any]) -> None:
        repository = self.repository if self.repository is not None else _repository_from_app_state()
        appender = getattr(repository, "append_email_outbox", None)
        if callable(appender):
            appender(entry)
            return
        LOCAL_OUTBOX_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOCAL_OUTBOX_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, default=str) + "\n")
