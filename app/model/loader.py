from __future__ import annotations

import pickle
import tempfile
from pathlib import Path
from typing import Any

from darts.models import NBEATSModel

from app.config import Settings
from app.schemas.prediction import ModelInfo
from app.services.storage import StorageBackend


class ModelLoader:
    def __init__(self, settings: Settings, storage: StorageBackend):
        self.settings = settings
        self.storage = storage
        self.cache_dir = Path(tempfile.mkdtemp(prefix="epi_forecast_model_"))
        self.model: NBEATSModel | None = None
        self.scaler: Any | None = None
        self.metadata: dict[str, Any] = {}
        self.latest: dict[str, Any] = {}
        self.load_error: str | None = None
        self._model_info = ModelInfo(
            model_id=settings.model_id,
            forecast_horizon=settings.forecast_horizon,
            git_commit=None,
        )

    @property
    def loaded(self) -> bool:
        return self.model is not None and self.scaler is not None

    @property
    def info(self) -> ModelInfo:
        return self._model_info

    def load(self) -> bool:
        try:
            self.latest = self._read_latest_manifest()
            model_key = self.latest.get("model_key") or self.settings.model_object_key
            scaler_key = self.latest.get("scaler_key") or f"{self.settings.s3_model_prefix.strip('/')}/scaler.pkl"
            metadata_key = (
                self.latest.get("metadata_key") or f"{self.settings.s3_model_prefix.strip('/')}/metadata.json"
            )
            checkpoint_key = self.latest.get("checkpoint_key") or f"{model_key}.ckpt"

            model_path = self._download_to_cache(model_key, "model.pt")
            if checkpoint_key and self.storage.exists(checkpoint_key):
                self._download_to_cache(checkpoint_key, "model.pt.ckpt")
            scaler_path = self._download_to_cache(scaler_key, "scaler.pkl")

            self.metadata = self.storage.read_json(metadata_key) if self.storage.exists(metadata_key) else {}
            self.model = NBEATSModel.load(str(model_path))
            with scaler_path.open("rb") as file:
                self.scaler = pickle.load(file)

            model_id = (
                self.latest.get("model_id")
                or self.metadata.get("model_id")
                or self.metadata.get("model_version")
                or self.settings.model_id
            )
            artifact_uri = self._artifact_uri(model_key)
            self._model_info = ModelInfo(
                model_id=str(model_id),
                forecast_horizon=self.settings.forecast_horizon,
                git_commit=None,
                artifact_version=self.latest.get("model_version") or self.metadata.get("model_version"),
                artifact_uri=artifact_uri,
            )
            self.load_error = None
            return True
        except Exception as exc:
            self.model = None
            self.scaler = None
            self.load_error = str(exc)
            return False

    def ensure_loaded(self) -> None:
        if self.loaded:
            return
        if self.load():
            return
        raise RuntimeError(f"Model artifacts could not be loaded: {self.load_error}")

    def _read_latest_manifest(self) -> dict[str, Any]:
        prefix = self.settings.s3_model_prefix.strip("/")
        latest_key = f"{prefix}/latest.json"
        if self.storage.exists(latest_key):
            payload = self.storage.read_json(latest_key)
            if isinstance(payload, dict):
                return payload
        family_latest_key = f"{prefix}/nbeats_norte/latest.json"
        if self.storage.exists(family_latest_key):
            payload = self.storage.read_json(family_latest_key)
            if isinstance(payload, dict):
                return payload
        return {}

    def _download_to_cache(self, key: str, filename: str) -> Path:
        target = self.cache_dir / filename
        target.write_bytes(self.storage.read_bytes(key))
        return target

    def _artifact_uri(self, model_key: str) -> str:
        bucket_name = self.settings.s3_bucket_name
        if bucket_name:
            return f"s3://{bucket_name}/{model_key}"
        return model_key
