from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class CatalogItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    workspace_id: str
    title: str
    summary: str
    slug: str
    price_minor: int
    currency: str
    instructor: str
    lesson_count: int
    level: str
    category: str

    @property
    def public_dict(self) -> dict:
        return {
            "id": self.id,
            "workspaceId": self.workspace_id,
            "title": self.title,
            "summary": self.summary,
            "slug": self.slug,
            "priceMinor": self.price_minor,
            "currency": self.currency,
            "instructor": self.instructor,
            "lessonCount": self.lesson_count,
            "level": self.level,
            "category": self.category,
        }


class CatalogModule(BaseModel):
    id: str
    title: str
    lesson_count: int


class CatalogDetail(CatalogItem):
    outcomes: list[str]
    modules: list[CatalogModule]


class CatalogResponse(BaseModel):
    items: list[CatalogItem]
