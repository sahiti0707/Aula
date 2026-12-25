"""Demo persistence adapters.

``InMemoryDemoRepository`` is exported lazily so importing small extension
modules (such as ``auth_extension``) does not eagerly load the full seed data
and trigger package-level circular imports.
"""

from __future__ import annotations

from typing import Any

__all__ = ["InMemoryDemoRepository"]


def __getattr__(name: str) -> Any:
    if name == "InMemoryDemoRepository":
        from app.adapters.demo.repository import InMemoryDemoRepository

        return InMemoryDemoRepository
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
