from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.dependencies import get_app_settings, get_metadata_service, get_storage, require_api_key
from app.config import Settings
from app.model.preprocessing import parse_epidemiological_csv
from app.schemas.dataset import DatasetMetadata, DatasetUploadResponse
from app.schemas.job import JobState
from app.services.metadata_service import MetadataService, dataset_file_key
from app.services.storage import StorageBackend
from app.utils import make_id, sha256_bytes, utc_now_iso

router = APIRouter(prefix="/datasets", tags=["datasets"], dependencies=[Depends(require_api_key)])


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=DatasetUploadResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    epidemiological_event: str = Form(...),
    geographic_scope: str = Form(...),
    reference_start: date = Form(...),
    reference_end: date = Form(...),
    source: str | None = Form(default=None),
    uploaded_by: str | None = Form(default=None),
    settings: Settings = Depends(get_app_settings),
    storage: StorageBackend = Depends(get_storage),
    metadata_service: MetadataService = Depends(get_metadata_service),
) -> DatasetUploadResponse:
    content_type = file.content_type or "application/octet-stream"
    if content_type not in settings.allowed_content_types:
        raise HTTPException(status_code=415, detail=f"Unsupported content type: {content_type}")
    if reference_end < reference_start:
        raise HTTPException(status_code=422, detail="reference_end must be on or after reference_start")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded CSV is empty")
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=413, detail="Uploaded file is too large")

    try:
        parse_epidemiological_csv(data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    now = utc_now_iso()
    dataset_id = make_id("ds")
    job_id = make_id("job")
    metadata = DatasetMetadata(
        dataset_id=dataset_id,
        job_id=job_id,
        original_filename=file.filename or "dataset.csv",
        content_type=content_type,
        size_bytes=len(data),
        sha256=sha256_bytes(data),
        uploaded_at=now,
        uploaded_by=uploaded_by,
        epidemiological_event=epidemiological_event,
        geographic_scope=geographic_scope,
        reference_start=reference_start,
        reference_end=reference_end,
        source=source,
        schema_version=settings.input_schema_version,
        status="pending",
    )
    job = JobState(job_id=job_id, dataset_id=dataset_id, status="pending", created_at=now)

    storage.write_bytes(dataset_file_key(dataset_id), data)
    metadata_service.save_dataset(metadata)
    metadata_service.save_job(job)
    return DatasetUploadResponse(dataset_id=dataset_id, job_id=job_id, uploaded_at=now)


@router.get("/{dataset_id}", response_model=DatasetMetadata)
def get_dataset(
    dataset_id: str,
    metadata_service: MetadataService = Depends(get_metadata_service),
    _: None = Depends(require_api_key),
) -> DatasetMetadata:
    metadata = metadata_service.get_dataset(dataset_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return metadata
