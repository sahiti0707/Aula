from __future__ import annotations

from typing import Protocol

from app.modules.catalog.models import ProductRecord
from app.modules.courses.models import CourseRecord, LessonRecord, ModuleRecord


class CatalogRepository(Protocol):
    def list_public_courses(self) -> list[CourseRecord]: ...

    def get_public_course(self, course_id: str) -> CourseRecord | None: ...

    def list_public_modules(self, course_id: str) -> list[ModuleRecord]: ...

    def list_public_lessons(self, course_id: str) -> list[LessonRecord]: ...

    def list_products(self) -> list[ProductRecord]: ...

    def get_product_for_course(self, course_id: str) -> ProductRecord | None: ...
