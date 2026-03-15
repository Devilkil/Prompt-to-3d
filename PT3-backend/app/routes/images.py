import os

from fastapi import APIRouter, HTTPException, Path, status
from fastapi.responses import FileResponse

from app.services.pipeline import pipeline

router = APIRouter(tags=["images"])

_PNG_MEDIA_TYPE = "image/png"


@router.get("/image/{job_id}", response_class=FileResponse)
def get_image(
    job_id: str = Path(..., pattern=r"^[a-f0-9]{10}$"),
) -> FileResponse:
    """
    Return the generated PNG for a job.

    - **200 OK** – image/png stream
    - **404 Not Found** – job still running or ID unknown
    """
    path = pipeline.image_path(job_id)
    if not os.path.exists(path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not ready yet. The job may still be running.",
        )
    return FileResponse(path, media_type=_PNG_MEDIA_TYPE)


@router.get("/latest-image", response_class=FileResponse)
def latest_image() -> FileResponse:
    """Return the most recently generated image."""
    path = pipeline.latest_image()
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No images generated yet.",
        )
    return FileResponse(path, media_type=_PNG_MEDIA_TYPE)
