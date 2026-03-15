import os

from fastapi import APIRouter, HTTPException, Path, status
from fastapi.responses import FileResponse, Response

from app.services.pipeline import pipeline

router = APIRouter(tags=["models"])

_GLB_MEDIA_TYPE = "model/gltf-binary"


@router.head("/latest.glb")
def head_latest_glb() -> Response:
    """HEAD pre-check — returns 200 if a GLB exists, 404 if not."""
    path = pipeline.latest_glb()
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return Response(headers={"content-type": _GLB_MEDIA_TYPE})


@router.get("/latest.glb", response_class=FileResponse)
def latest_glb() -> FileResponse:
    """Return the most recently generated .glb file."""
    path = pipeline.latest_glb()
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No GLB files found yet.",
        )
    return FileResponse(path, media_type=_GLB_MEDIA_TYPE)


@router.get("/glb/{filename}", response_class=FileResponse)
def get_glb_by_id(
    filename: str = Path(..., pattern=r"^[a-f0-9]{10}\.glb$"),
) -> FileResponse:
    """
    Return a specific .glb by job id filename, e.g. `/glb/a1b2c3d4e5.glb`.

    - **200 OK** – file stream
    - **404 Not Found** – job not complete or id unknown
    """
    path = pipeline.glb_path(filename)
    if not os.path.exists(path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="GLB not ready yet. Poll /status/{job_id} for progress.",
        )
    return FileResponse(path, media_type=_GLB_MEDIA_TYPE)
