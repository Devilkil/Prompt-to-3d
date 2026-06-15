from pydantic import BaseModel, field_validator

from app.core.quality import QualityPreset


MAX_PROMPT_CHARS = 500


class GenerateRequest(BaseModel):
    prompt: str
    quality_preset: QualityPreset = QualityPreset.BALANCED

    @field_validator("prompt")
    @classmethod
    def prompt_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Prompt must not be empty")
        if len(v) > MAX_PROMPT_CHARS:
            raise ValueError(f"Prompt must be {MAX_PROMPT_CHARS} characters or fewer")
        return v


class GenerateResponse(BaseModel):
    status: str
    job_id: str
    quality_preset: QualityPreset
