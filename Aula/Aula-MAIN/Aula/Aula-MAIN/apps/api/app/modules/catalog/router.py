from typing import Annotated

from fastapi import APIRouter, Depends

from app.kernel.dependencies import get_container
from app.modules.catalog.schemas import CatalogResponse

router = APIRouter(prefix="/catalog", tags=["public-catalog"])


@router.get("", response_model=CatalogResponse)
def list_catalog(container=Depends(get_container)) -> CatalogResponse:
    return container.catalog.list()


@router.get("/{course_id}", response_model=dict)
def catalog_detail(course_id: str, container=Depends(get_container)) -> dict:
    return container.catalog.detail(course_id).model_dump(by_alias=True)
