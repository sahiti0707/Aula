from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PresignUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=200)
    size_bytes: int = Field(ge=1)


class PresignUploadResponse(BaseModel):
    url: str
    method: str
    storage_key: str
    headers: dict[str, str] | None = None
    fields: dict[str, str] | None = None
    expires_at: datetime


class PresignDownloadResponse(BaseModel):
    url: str
    storage_key: str
    expires_at: datetime
