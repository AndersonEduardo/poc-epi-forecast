from __future__ import annotations

from app.schemas.dataset import DatasetMetadata
from app.schemas.job import JobState
from app.services.storage import StorageBackend


class MetadataService:
    def __init__(self, storage: StorageBackend):
        self.storage = storage

    def save_dataset(self, metadata: DatasetMetadata) -> None:
        self.storage.write_json(dataset_metadata_key(metadata.dataset_id), metadata.model_dump(mode="json"))

    def get_dataset(self, dataset_id: str) -> DatasetMetadata | None:
        key = dataset_metadata_key(dataset_id)
        if not self.storage.exists(key):
            return None
        return DatasetMetadata.model_validate(self.storage.read_json(key))

    def save_job(self, job: JobState) -> None:
        self.storage.write_json(job_key(job.job_id), job.model_dump(mode="json"))

    def get_job(self, job_id: str) -> JobState | None:
        key = job_key(job_id)
        if not self.storage.exists(key):
            return None
        return JobState.model_validate(self.storage.read_json(key))

    def list_jobs(self) -> list[JobState]:
        jobs = [
            JobState.model_validate(self.storage.read_json(key))
            for key in self.storage.list_keys("state/jobs", ".json")
        ]
        return sorted(jobs, key=lambda job: job.created_at)

    def list_pending_jobs(self) -> list[JobState]:
        return [job for job in self.list_jobs() if job.status == "pending"]

    def requeue_processing_jobs(self, reason: str) -> int:
        count = 0
        for job in self.list_jobs():
            if job.status == "processing":
                job.status = "pending"
                job.error = reason
                self.save_job(job)
                count += 1
        return count


def dataset_file_key(dataset_id: str) -> str:
    return f"data/raw/{dataset_id}/dataset.csv"


def dataset_metadata_key(dataset_id: str) -> str:
    return f"data/raw/{dataset_id}/metadata.json"


def job_key(job_id: str) -> str:
    return f"state/jobs/{job_id}.json"
