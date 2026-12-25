"""Identity module exports.

``IdentityService`` is exported lazily so importing ``identity.models`` from
persistence adapters does not trigger a package-level circular import.
"""

from __future__ import annotations

from typing import Any

__all__ = ["DemoSessionResponse", "IdentityService", "UserPublic"]


def __getattr__(name: str) -> Any:
    if name in {"DemoSessionResponse", "UserPublic"}:
        from app.modules.identity import schemas

        return getattr(schemas, name)
    if name == "IdentityService":
        from app.modules.identity.service import IdentityService

        return IdentityService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
