from app.schemas.job import JobState
from app.services.metadata_service import MetadataService
from app.services.storage import FilesystemStorage
from app.utils import sha256_bytes


def test_sha256_bytes() -> None:
    assert sha256_bytes(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_filesystem_storage_round_trip(tmp_path) -> None:
    storage = FilesystemStorage(tmp_path)
    storage.write_bytes("data/raw/ds_test/dataset.csv", b"data,RO,AC,AM,RR,PA,AP,TO\n2026-01,1,2,3,4,5,6,7\n")
    storage.write_json("state/jobs/job_test.json", {"status": "pending"})

    assert storage.read_bytes("data/raw/ds_test/dataset.csv").startswith(b"data")
    assert storage.read_json("state/jobs/job_test.json") == {"status": "pending"}


def test_metadata_service_lists_pending_jobs(tmp_path) -> None:
    service = MetadataService(FilesystemStorage(tmp_path))
    service.save_job(JobState(job_id="job_2", dataset_id="ds_2", status="completed", created_at="2026-01-02T00:00:00Z"))
    service.save_job(JobState(job_id="job_1", dataset_id="ds_1", status="pending", created_at="2026-01-01T00:00:00Z"))

    pending = service.list_pending_jobs()

    assert [job.job_id for job in pending] == ["job_1"]
