from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.materials.schemas import (
    MaterialCreateRequest,
    MaterialListResponse,
    MaterialPublic,
    MaterialUpdateRequest,
)

router = APIRouter(tags=["materials"])


@router.get(
    "/courses/{course_id}/materials",
    response_model=MaterialListResponse,
)
def list_materials(
    course_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> MaterialListResponse:
    return container.materials.list_materials(context, course_id)


@router.post(
    "/courses/{course_id}/materials",
    response_model=MaterialPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_material(
    course_id: str,
    payload: MaterialCreateRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> MaterialPublic:
    payload.course_id = course_id
    return container.materials.create_material(context, payload)


@router.get("/materials/{material_id}", response_model=MaterialPublic)
def get_material(
    material_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> MaterialPublic:
    return container.materials.get_material(context, material_id)


@router.put("/materials/{material_id}", response_model=MaterialPublic)
def update_material(
    material_id: str,
    payload: MaterialUpdateRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> MaterialPublic:
    return container.materials.update_material(context, material_id, payload)


@router.delete("/materials/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(
    material_id: str,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> Response:
    container.materials.delete_material(context, material_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
