from app.config import Settings
from app.schemas.prediction import ModelInfo


class ModelLoader:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model_info = ModelInfo(
            model_id=settings.model_id,
            forecast_horizon=settings.forecast_horizon,
            git_commit=None,
        )

    @property
    def loaded(self) -> bool:
        return True

    @property
    def info(self) -> ModelInfo:
        return self._model_info
