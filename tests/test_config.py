from app.config import Settings
from app.services.storage import FilesystemStorage, build_storage


def test_local_storage_backend_is_default(tmp_path) -> None:
    settings = Settings(local_storage_path=tmp_path, scheduler_enabled=False)

    storage = build_storage(settings)

    assert isinstance(storage, FilesystemStorage)
    assert storage.health_check() is True


def test_s3_backend_requires_bucket_name() -> None:
    settings = Settings(storage_backend="s3", s3_bucket_name=None, scheduler_enabled=False)

    try:
        build_storage(settings)
    except ValueError as exc:
        assert "S3_BUCKET_NAME" in str(exc)
    else:
        raise AssertionError("Expected S3 backend without bucket to fail")
