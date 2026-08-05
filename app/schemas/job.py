from typing import Literal

from pydantic import BaseModel

JobStatus = Literal["pending", "processing", "completed", "failed"]


class JobState(BaseModel):
    job_id: str
    dataset_id: str
    status: JobStatus
    created_at: str
    started_at: str | None = None
    completed_at: str | None = None
    model_id: str | None = None
    prediction_id: str | None = None
    attempt: int = 0
    error: str | None = None
