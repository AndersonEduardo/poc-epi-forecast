from __future__ import annotations

from app.schemas.prediction import Prediction
from app.services.storage import StorageBackend


class PredictionRepository:
    def __init__(self, storage: StorageBackend):
        self.storage = storage

    def save(self, prediction: Prediction) -> None:
        self.storage.write_json(prediction_key(prediction.prediction_id), prediction.model_dump(mode="json"))

    def get(self, prediction_id: str) -> Prediction | None:
        key = prediction_key(prediction_id)
        if not self.storage.exists(key):
            return None
        return Prediction.model_validate(self.storage.read_json(key))

    def latest(self) -> Prediction | None:
        predictions = [
            Prediction.model_validate(self.storage.read_json(key))
            for key in self.storage.list_keys("predictions", "prediction.json")
        ]
        if not predictions:
            return None
        return sorted(predictions, key=lambda pred: pred.generated_at)[-1]


def prediction_key(prediction_id: str) -> str:
    return f"predictions/{prediction_id}/prediction.json"
