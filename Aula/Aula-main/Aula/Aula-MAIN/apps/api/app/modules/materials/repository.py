from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol

from app.modules.materials.models import MaterialAccessRecord, MaterialRecord


class MaterialRepository(Protocol):
    @contextmanager
    def transaction(self) -> Iterator[None]: ...

    def get_material(self, workspace_id: str, material_id: str) -> MaterialRecord | None: ...

    def list_materials(self, workspace_id: str, course_id: str) -> list[MaterialRecord]: ...

    def list_materials_for_user(
        self, workspace_id: str, user_id: str
    ) -> list[MaterialRecord]: ...

    def create_material(self, material: MaterialRecord) -> None: ...

    def update_material(self, material: MaterialRecord) -> None: ...

    def delete_material(self, workspace_id: str, material_id: str) -> None: ...

    def grant_access(self, access: MaterialAccessRecord) -> None: ...

    def revoke_access(self, workspace_id: str, material_id: str, user_id: str) -> None: ...

    def list_access(self, workspace_id: str, material_id: str) -> list[MaterialAccessRecord]: ...

    def has_access(
        self, workspace_id: str, material_id: str, user_id: str, now: datetime
    ) -> bool: ...
