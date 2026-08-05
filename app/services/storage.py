from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import Settings


class StorageBackend(Protocol):
    def write_bytes(self, key: str, data: bytes) -> None: ...

    def read_bytes(self, key: str) -> bytes: ...

    def write_json(self, key: str, payload: Any) -> None: ...

    def read_json(self, key: str) -> Any: ...

    def exists(self, key: str) -> bool: ...

    def list_keys(self, prefix: str, suffix: str | None = None) -> list[str]: ...

    def health_check(self) -> bool: ...


class FilesystemStorage:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write_bytes(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def read_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def write_json(self, key: str, payload: Any) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")

    def read_json(self, key: str) -> Any:
        return json.loads(self._path(key).read_text(encoding="utf-8"))

    def exists(self, key: str) -> bool:
        return self._path(key).exists()

    def list_keys(self, prefix: str, suffix: str | None = None) -> list[str]:
        base = self._path(prefix)
        if not base.exists():
            return []
        keys: list[str] = []
        for path in base.rglob("*"):
            if path.is_file():
                key = path.relative_to(self.root).as_posix()
                if suffix is None or key.endswith(suffix):
                    keys.append(key)
        return sorted(keys)

    def health_check(self) -> bool:
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root.exists() and self.root.is_dir()

    def _path(self, key: str) -> Path:
        clean_key = key.strip("/")
        path = (self.root / clean_key).resolve()
        root = self.root.resolve()
        if root not in path.parents and path != root:
            raise ValueError(f"Storage key escapes root: {key}")
        return path


class S3Storage:
    def __init__(self, bucket_name: str, region_name: str, client: Any | None = None):
        self.bucket_name = bucket_name
        self.client = client or boto3.client("s3", region_name=region_name)

    def write_bytes(self, key: str, data: bytes) -> None:
        self.client.put_object(Bucket=self.bucket_name, Key=self._key(key), Body=data)

    def read_bytes(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket_name, Key=self._key(key))
        return response["Body"].read()

    def write_json(self, key: str, payload: Any) -> None:
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=self._key(key),
            Body=json.dumps(payload, indent=2, sort_keys=True, default=str).encode("utf-8"),
            ContentType="application/json",
        )

    def read_json(self, key: str) -> Any:
        return json.loads(self.read_bytes(key).decode("utf-8"))

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=self._key(key))
            return True
        except ClientError as exc:
            status_code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if status_code == 404:
                return False
            raise

    def list_keys(self, prefix: str, suffix: str | None = None) -> list[str]:
        paginator = self.client.get_paginator("list_objects_v2")
        keys: list[str] = []
        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=self._key(prefix).rstrip("/") + "/"):
            for item in page.get("Contents", []):
                key = item["Key"]
                if suffix is None or key.endswith(suffix):
                    keys.append(key)
        return sorted(keys)

    def health_check(self) -> bool:
        try:
            self.client.list_objects_v2(Bucket=self.bucket_name, MaxKeys=1)
            return True
        except (BotoCoreError, ClientError):
            return False

    def _key(self, key: str) -> str:
        clean_key = key.strip("/")
        if ".." in clean_key.split("/"):
            raise ValueError(f"Storage key escapes bucket prefix: {key}")
        return clean_key


def build_storage(settings: Settings) -> StorageBackend:
    if settings.storage_backend in {"local", "filesystem"}:
        return FilesystemStorage(settings.local_storage_path)
    if settings.storage_backend == "s3":
        if not settings.s3_bucket_name:
            raise ValueError("S3_BUCKET_NAME is required when STORAGE_BACKEND=s3")
        return S3Storage(bucket_name=settings.s3_bucket_name, region_name=settings.aws_region)
    raise ValueError(f"Unsupported storage backend: {settings.storage_backend}")
