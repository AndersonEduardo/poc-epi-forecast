from pathlib import Path

from app.config import Settings
from app.model.loader import ModelLoader
from app.model.preprocessing import EpidemiologicalSeries
from app.scheduler.processing_job import ProcessingJobRunner
from app.schemas.dataset import DatasetMetadata
from app.schemas.job import JobState
from app.schemas.prediction import ForecastPoint
from app.services.metadata_service import MetadataService, dataset_file_key
from app.services.prediction_service import PredictionRepository
from app.services.storage import FilesystemStorage


class FakeForecaster:
    def predict(self, series: EpidemiologicalSeries) -> list[ForecastPoint]:
        return [
            ForecastPoint(date="2026-06-01", series="RO", point_estimate=1.0),
            ForecastPoint(date="2026-06-01", series="AC", point_estimate=2.0),
        ]


def test_processing_runner_completes_pending_job(tmp_path) -> None:
    settings = Settings(local_storage_path=tmp_path, scheduler_enabled=False, forecast_horizon=2)
    storage = FilesystemStorage(tmp_path)
    metadata_service = MetadataService(storage)
    prediction_repository = PredictionRepository(storage)
    dataset_id = "ds_test"
    job_id = "job_test"

    fixture = Path(__file__).parent / "fixtures" / "reference_input.csv"
    storage.write_bytes(dataset_file_key(dataset_id), fixture.read_bytes())
    metadata_service.save_dataset(
        DatasetMetadata(
            dataset_id=dataset_id,
            job_id=job_id,
            original_filename="reference_input.csv",
            content_type="text/csv",
            size_bytes=1,
            sha256="hash",
            uploaded_at="2026-08-03T00:00:00Z",
            epidemiological_event="dengue",
            geographic_scope="Brazil-SP",
            reference_start="2026-05-03",
            reference_end="2026-05-31",
        )
    )
    metadata_service.save_job(
        JobState(job_id=job_id, dataset_id=dataset_id, status="pending", created_at="2026-08-03T00:00:00Z")
    )

    runner = ProcessingJobRunner(
        settings,
        storage,
        metadata_service,
        prediction_repository,
        ModelLoader(settings, storage),
        forecaster=FakeForecaster(),
    )
    job = runner.process_next_pending()

    assert job is not None
    assert job.status == "completed"
    assert job.prediction_id is not None
    assert metadata_service.get_dataset(dataset_id).status == "completed"
    prediction = prediction_repository.get(job.prediction_id)
    assert prediction is not None
    assert len(prediction.forecast) == 2
