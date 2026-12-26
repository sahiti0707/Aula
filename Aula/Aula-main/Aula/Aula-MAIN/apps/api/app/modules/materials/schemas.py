from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class MaterialPublic(BaseModel):
    id: str
    course_id: str
    module_id: str | None
    lesson_id: str | None
    title: str
    description: str | None
    material_type: str
    content_type: str | None
    size_bytes: int
    storage_key: str | None
    external_url: str | None
    uploaded_by: str
    status: str
    created_at: datetime
    updated_at: datetime | None


class MaterialCreateRequest(BaseModel):
    course_id: str
    module_id: str | None = None
    lesson_id: str | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    material_type: str = Field(pattern="^(file|link|youtube|text)$")
    content_type: str | None = Field(default=None, max_length=100)
    size_bytes: int = Field(ge=0, default=0)
    storage_key: str | None = None
    external_url: str | None = None


class MaterialUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    module_id: str | None = None
    lesson_id: str | None = None
    material_type: str | None = Field(default=None, pattern="^(file|link|youtube|text)$")
    content_type: str | None = Field(default=None, max_length=100)
    size_bytes: int | None = Field(default=None, ge=0)
    storage_key: str | None = None
    external_url: str | None = None
    status: str | None = Field(default=None, pattern="^(active|archived)$")


class MaterialListResponse(BaseModel):
    items: list[MaterialPublic]


class MaterialAccessPublic(BaseModel):
    id: str
    material_id: str
    user_id: str
    role: str
    granted_at: datetime
