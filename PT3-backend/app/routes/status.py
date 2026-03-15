from fastapi import APIRouter, HTTPException, Path, status

from app.core.job_registry import registry
from app.schemas.job import JobStatusResponse

router = APIRouter(tags=["status"])


@router.get("/status/{job_id}", response_model=JobStatusResponse)
def get_job_status(
    job_id: str = Path(..., pattern=r"^[a-f0-9]{10}$"),
) -> JobStatusResponse:
    """
    Poll the status of a generation job.

    Status progression:
        queued → sdxl_running → converting → done | failed

    - **200 OK** – returns current job state
    - **404 Not Found** – unknown job_id
    """
    record = registry.get(job_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )
    return JobStatusResponse(
        job_id=record.job_id,
        status=record.status,
        prompt=record.prompt,
        created_at=record.created_at,
        error=record.error,
    )
