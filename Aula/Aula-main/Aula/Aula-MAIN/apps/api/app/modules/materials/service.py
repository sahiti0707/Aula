from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from app.kernel.clock import Clock
from app.kernel.context import RequestContext
from app.kernel.errors import APIError
from app.kernel.ids import new_id
from app.modules.access import AccessService
from app.modules.courses import CourseService
from app.modules.materials.models import MaterialAccessRecord, MaterialRecord
from app.modules.materials.repository import MaterialRepository
from app.modules.materials.schemas import (
    MaterialCreateRequest,
    MaterialListResponse,
    MaterialPublic,
    MaterialUpdateRequest,
)


def _material_public(material: MaterialRecord) -> MaterialPublic:
    return MaterialPublic(
        id=material.id,
        course_id=material.course_id,
        module_id=material.module_id,
        lesson_id=material.lesson_id,
        title=material.title,
        description=material.description,
        material_type=material.material_type,
        content_type=material.content_type,
        size_bytes=material.size_bytes,
        storage_key=material.storage_key,
        external_url=material.external_url,
        uploaded_by=material.uploaded_by,
        status=material.status,
        created_at=material.created_at,
        updated_at=material.updated_at,
    )


class MaterialService:
    def __init__(
        self,
        repository: MaterialRepository,
        courses: CourseService,
        access: AccessService,
        clock: Clock,
    ) -> None:
        self.repository = repository
        self.courses = courses
        self.access = access
        self.clock = clock

    def list_materials(
        self, context: RequestContext, course_id: str
    ) -> MaterialListResponse:
        self.courses.get_course(context, course_id)
        now = self.clock.now()
        materials = []
        for material in self.repository.list_materials(context.workspace_id, course_id):
            if material.status != "active":
                continue
            if not context.is_staff:
                if not self.repository.has_access(
                    context.workspace_id, material.id, context.user_id, now
                ):
                    continue
            materials.append(_material_public(material))
        return MaterialListResponse(items=materials)

    def get_material(
        self, context: RequestContext, material_id: str
    ) -> MaterialPublic:
        now = self.clock.now()
        material = self.repository.get_material(context.workspace_id, material_id)
        if material is None:
            raise APIError(404, "not_found", "Material not found.")
        self.courses.get_course(context, material.course_id)
        if not context.is_staff:
            if not self.repository.has_access(
                context.workspace_id, material.id, context.user_id, now
            ):
                raise APIError(404, "not_found", "Material not found.")
        return _material_public(material)

    def create_material(
        self, context: RequestContext, payload: MaterialCreateRequest
    ) -> MaterialPublic:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can post materials.")
        self.courses.get_course(context, payload.course_id)
        now = self.clock.now()

        # Validate type-specific fields
        if payload.material_type == "file" and not payload.storage_key:
            raise APIError(400, "invalid_request", "File materials require a storage key.")
        if payload.material_type in ("link", "youtube") and not payload.external_url:
            raise APIError(400, "invalid_request", "Link/YouTube materials require a URL.")

        material = MaterialRecord(
            id=new_id(),
            workspace_id=context.workspace_id,
            course_id=payload.course_id,
            module_id=payload.module_id,
            lesson_id=payload.lesson_id,
            title=payload.title,
            description=payload.description,
            material_type=payload.material_type,
            content_type=payload.content_type,
            size_bytes=payload.size_bytes,
            storage_key=payload.storage_key,
            external_url=payload.external_url,
            uploaded_by=context.user_id,
            status="active",
            created_at=now,
            updated_at=None,
        )
        with self.repository.transaction():
            self.repository.create_material(material)
            self.repository.grant_access(
                MaterialAccessRecord(
                    id=new_id(),
                    workspace_id=context.workspace_id,
                    material_id=material.id,
                    user_id=context.user_id,
                    role="uploader",
                    granted_at=now,
                )
            )
        return _material_public(material)

    def update_material(
        self, context: RequestContext, material_id: str, payload: MaterialUpdateRequest
    ) -> MaterialPublic:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can update materials.")
        now = self.clock.now()
        material = self.repository.get_material(context.workspace_id, material_id)
        if material is None:
            raise APIError(404, "not_found", "Material not found.")
        if material.uploaded_by != context.user_id and not context.can("course.manage"):
            raise APIError(403, "permission_denied", "You are not the material owner.")
        if payload.title is not None:
            material.title = payload.title
        if payload.description is not None:
            material.description = payload.description
        if payload.module_id is not None:
            material.module_id = payload.module_id
        if payload.lesson_id is not None:
            material.lesson_id = payload.lesson_id
        if payload.material_type is not None:
            material.material_type = payload.material_type
        if payload.content_type is not None:
            material.content_type = payload.content_type
        if payload.size_bytes is not None:
            material.size_bytes = payload.size_bytes
        if payload.storage_key is not None:
            material.storage_key = payload.storage_key
        if payload.external_url is not None:
            material.external_url = payload.external_url
        if payload.status is not None:
            material.status = payload.status
        material.updated_at = now
        with self.repository.transaction():
            self.repository.update_material(material)
        return _material_public(material)

    def delete_material(self, context: RequestContext, material_id: str) -> None:
        if not context.is_staff:
            raise APIError(403, "permission_denied", "Only faculty can delete materials.")
        material = self.repository.get_material(context.workspace_id, material_id)
        if material is None:
            raise APIError(404, "not_found", "Material not found.")
        if material.uploaded_by != context.user_id and not context.can("course.manage"):
            raise APIError(403, "permission_denied", "You are not the material owner.")
        with self.repository.transaction():
            self.repository.delete_material(context.workspace_id, material_id)
