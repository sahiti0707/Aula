from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ProductRecord:
    """Public storefront projection of a published course."""

    id: str
    course_id: str
    workspace_id: str
    price_minor: int
    currency: str
    instructor: str
    lesson_count: int
    level: str
    category: str
    outcomes: tuple[str, ...] = field(default_factory=tuple)
    status: str = "active"
