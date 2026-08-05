from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_metadata_service, require_api_key
from app.schemas.job import JobState
from app.services.metadata_service import MetadataService

router = APIRouter(prefix="/jobs", tags=["jobs"], dependencies=[Depends(require_api_key)])


@router.get("/{job_id}", response_model=JobState)
def get_job(job_id: str, metadata_service: MetadataService = Depends(get_metadata_service)) -> JobState:
    job = metadata_service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
