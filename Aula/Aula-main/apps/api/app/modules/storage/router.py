from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.kernel.context import RequestContext
from app.kernel.dependencies import get_container, workspace_context
from app.modules.storage.schemas import (
    PresignDownloadResponse,
    PresignUploadRequest,
    PresignUploadResponse,
)

router = APIRouter(tags=["storage"])
local_router = APIRouter(tags=["storage"])


@router.post("/storage/presign-upload", response_model=PresignUploadResponse)
def presign_upload(
    payload: PresignUploadRequest,
    context: Annotated[RequestContext, Depends(workspace_context)],
    container=Depends(get_container),
) -> PresignUploadResponse:
    result = container.storage.presign_upload(
        context,
        filename=payload.filename,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
    )
    return PresignUploadResponse(**result)


@router.get("/storage/presign-download", response_model=PresignDownloadResponse)
def presign_download(
    context: Annotated[RequestContext, Depends(workspace_context)],
    key: str = Query(..., min_length=1),
    container=Depends(get_container),
) -> PresignDownloadResponse:
    result = container.storage.presign_download(context, key=key)
    return PresignDownloadResponse(**result)


# Local transfer routes (mounted at /api/v1). These verify HMAC signatures and do not
# require workspace auth because possession of the signed URL is the capability.

@local_router.put("/storage/local/{key:path}")
async def local_put(
    key: str,
    request: Request,
    expires: int = Query(...),
    sig: str = Query(..., min_length=16),
    container=Depends(get_container),
) -> Response:
    data = await request.body()
    content_type = request.headers.get("content-type")
    _, resolved_type = container.storage.local_put(
        key=key, data=data, content_type=content_type, expires=expires, sig=sig
    )
    return Response(status_code=200, media_type=resolved_type)


@local_router.get("/storage/local/{key:path}")
def local_get(
    key: str,
    expires: int = Query(...),
    sig: str = Query(..., min_length=16),
    container=Depends(get_container),
) -> Response:
    data, content_type = container.storage.local_get(key=key, expires=expires, sig=sig)
    return Response(content=data, media_type=content_type, status_code=200)
