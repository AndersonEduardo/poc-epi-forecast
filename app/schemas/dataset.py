from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

DatasetStatus = Literal["pending", "processing", "completed", "failed"]


class DatasetMetadata(BaseModel):
    dataset_id: str
    job_id: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    uploaded_at: str
    uploaded_by: str | None = None
    epidemiological_event: str
    geographic_scope: str
    reference_start: date
    reference_end: date
    source: str | None = None
    schema_version: str = "1.0"
    status: DatasetStatus = "pending"


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    job_id: str
    status: str = Field(default="pending")
    uploaded_at: str
