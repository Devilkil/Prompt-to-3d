from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import current_user
from app.schemas.generate import GenerateRequest, GenerateResponse
from app.services.auth_service import SessionUser
from app.services.pipeline import pipeline

router = APIRouter(tags=["generate"])


@router.post(
    "/generate",
    response_model=GenerateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def generate(
    body: GenerateRequest,
    user: SessionUser = Depends(current_user),
) -> GenerateResponse:
    """
    Start a 3D generation job.

    - **202 Accepted** – job queued, returns `job_id`
    - **409 Conflict** – pipeline is already running
    """
    job_id = pipeline.start_job(user.user_id, body.prompt, body.quality_preset)

    if job_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pipeline is busy. Wait for the current job to finish.",
        )

    return GenerateResponse(status="started", job_id=job_id, quality_preset=body.quality_preset)
