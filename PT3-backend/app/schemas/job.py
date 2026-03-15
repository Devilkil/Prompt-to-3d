from datetime import datetime

from pydantic import BaseModel

from app.core.job_registry import JobStatus


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    prompt: str
    created_at: datetime
    error: str | None = None
