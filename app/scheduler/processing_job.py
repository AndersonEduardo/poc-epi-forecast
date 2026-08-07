from __future__ import annotations

import json
import logging
from time import perf_counter

from app.config import Settings
from app.model.inference import DartsNBeatsForecaster
from app.model.loader import ModelLoader
from app.model.preprocessing import parse_epidemiological_csv
from app.schemas.job import JobState
from app.schemas.prediction import Prediction, PredictionInput, PredictionProcessing
from app.services.metadata_service import MetadataService, dataset_file_key
from app.services.prediction_service import PredictionRepository
from app.services.storage import StorageBackend
from app.utils import make_id, utc_now_iso

logger = logging.getLogger(__name__)


class ProcessingJobRunner:
    def __init__(
        self,
        settings: Settings,
        storage: StorageBackend,
        metadata_service: MetadataService,
        prediction_repository: PredictionRepository,
        model_loader: ModelLoader,
        forecaster: object | None = None,
    ):
        self.settings = settings
        self.storage = storage
        self.metadata_service = metadata_service
        self.prediction_repository = prediction_repository
        self.model_loader = model_loader
        self.forecaster = forecaster or DartsNBeatsForecaster(settings, model_loader)

    def process_next_pending(self) -> JobState | None:
        pending = self.metadata_service.list_pending_jobs()
        if not pending:
            return None
        return self.process_job(pending[0])

    def process_job(self, job: JobState) -> JobState:
        started_at = utc_now_iso()
        job.status = "processing"
        job.started_at = started_at
        job.attempt += 1
        job.error = None
        job.model_id = self.model_loader.info.model_id
        self.metadata_service.save_job(job)
        log_event("prediction_started", job_id=job.job_id, dataset_id=job.dataset_id, model_version=job.model_id)

        try:
            started = perf_counter()
            dataset = self.metadata_service.get_dataset(job.dataset_id)
            if dataset is None:
                raise ValueError("Dataset metadata not found")
            series = parse_epidemiological_csv(self.storage.read_bytes(dataset_file_key(job.dataset_id)))
            forecast = self.forecaster.predict(series)
            prediction_id = make_id("pred")
            prediction = Prediction(
                prediction_id=prediction_id,
                job_id=job.job_id,
                dataset_id=job.dataset_id,
                model=self.model_loader.info,
                input=PredictionInput(
                    epidemiological_event=dataset.epidemiological_event,
                    geographic_scope=dataset.geographic_scope,
                    reference_end=dataset.reference_end.isoformat(),
                    observations=len(series),
                ),
                generated_at=utc_now_iso(),
                forecast=forecast,
                processing=PredictionProcessing(
                    duration_ms=round((perf_counter() - started) * 1000),
                    input_schema_version=self.settings.input_schema_version,
                    warnings=[],
                ),
            )
            self.prediction_repository.save(prediction)
            dataset.status = "completed"
            self.metadata_service.save_dataset(dataset)
            job.status = "completed"
            job.completed_at = utc_now_iso()
            job.prediction_id = prediction_id
            self.metadata_service.save_job(job)
            log_event(
                "prediction_completed",
                job_id=job.job_id,
                dataset_id=job.dataset_id,
                prediction_id=prediction_id,
                model_version=job.model_id,
                duration_ms=prediction.processing.duration_ms,
            )
            return job
        except Exception as exc:
            if job.attempt < self.settings.max_processing_attempts:
                job.status = "pending"
            else:
                job.status = "failed"
                dataset = self.metadata_service.get_dataset(job.dataset_id)
                if dataset is not None:
                    dataset.status = "failed"
                    self.metadata_service.save_dataset(dataset)
            job.error = str(exc)
            self.metadata_service.save_job(job)
            log_event(
                "prediction_failed",
                level="ERROR",
                job_id=job.job_id,
                dataset_id=job.dataset_id,
                model_version=job.model_id,
                error=str(exc),
                attempt=job.attempt,
            )
            return job


def log_event(event: str, level: str = "INFO", **fields: object) -> None:
    payload = {"timestamp": utc_now_iso(), "level": level, "event": event, **fields}
    logger.log(logging.getLevelName(level), json.dumps(payload, sort_keys=True))
