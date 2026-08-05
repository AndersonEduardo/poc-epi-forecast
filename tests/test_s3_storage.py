from io import BytesIO

from botocore.stub import Stubber

from app.services.storage import S3Storage


def test_s3_storage_writes_and_reads_bytes(s3_client) -> None:
    storage = S3Storage("bucket", "sa-east-1", client=s3_client)
    stubber = Stubber(s3_client)
    stubber.add_response("put_object", {}, {"Bucket": "bucket", "Key": "data/raw/file.csv", "Body": b"abc"})
    stubber.add_response(
        "get_object",
        {"Body": BytesIO(b"abc")},
        {"Bucket": "bucket", "Key": "data/raw/file.csv"},
    )

    with stubber:
        storage.write_bytes("data/raw/file.csv", b"abc")
        assert storage.read_bytes("data/raw/file.csv") == b"abc"


def test_s3_storage_json_and_list(s3_client) -> None:
    storage = S3Storage("bucket", "sa-east-1", client=s3_client)
    stubber = Stubber(s3_client)
    stubber.add_response(
        "put_object",
        {},
        {
            "Bucket": "bucket",
            "Key": "state/jobs/job.json",
            "Body": b'{\n  "status": "pending"\n}',
            "ContentType": "application/json",
        },
    )
    stubber.add_response(
        "list_objects_v2",
        {"Contents": [{"Key": "state/jobs/job.json"}]},
        {"Bucket": "bucket", "Prefix": "state/jobs/"},
    )

    with stubber:
        storage.write_json("state/jobs/job.json", {"status": "pending"})
        assert storage.list_keys("state/jobs", ".json") == ["state/jobs/job.json"]


def test_s3_health_check(s3_client) -> None:
    storage = S3Storage("bucket", "sa-east-1", client=s3_client)
    stubber = Stubber(s3_client)
    stubber.add_response("list_objects_v2", {}, {"Bucket": "bucket", "MaxKeys": 1})

    with stubber:
        assert storage.health_check() is True
