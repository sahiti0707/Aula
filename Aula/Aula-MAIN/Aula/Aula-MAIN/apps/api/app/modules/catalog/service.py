from __future__ import annotations

from app.kernel.errors import APIError
from app.modules.catalog.models import ProductRecord
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.schemas import CatalogDetail, CatalogItem, CatalogModule, CatalogResponse


class CatalogService:
    """Read-only storefront query over published, public course records."""

    def __init__(self, repository: CatalogRepository) -> None:
        self.repository = repository

    def _item(self, course, product: ProductRecord) -> CatalogItem:
        return CatalogItem(
            id=product.id,
            workspace_id=course.workspace_id,
            title=course.title,
            summary=course.summary,
            slug=course.slug,
            price_minor=product.price_minor,
            currency=product.currency,
            instructor=product.instructor,
            lesson_count=product.lesson_count,
            level=product.level,
            category=product.category,
        )

    def list(self) -> CatalogResponse:
        products = {item.course_id: item for item in self.repository.list_products()}
        items = [
            self._item(course, products[course.id])
            for course in self.repository.list_public_courses()
            if course.id in products
        ]
        return CatalogResponse(items=items)

    def detail(self, course_id: str) -> CatalogDetail:
        course = self.repository.get_public_course(course_id)
        product = self.repository.get_product_for_course(course_id)
        if course is None or product is None:
            raise APIError(404, "not_found", "Catalog item not found.")
        modules = [
            CatalogModule(
                id=module.id,
                title=module.title,
                lesson_count=sum(
                    1
                    for lesson in self.repository.list_public_modules(course_id)
                    if lesson.module_id == module.id
                ),
            )
            for module in self.repository.list_public_modules(course_id)
        ]
        return CatalogDetail(
            **self._item(course, product).model_dump(),
            outcomes=list(product.outcomes),
            modules=modules,
        )
