from fastapi import Depends, Header, HTTPException, Request, status

from app.config import Settings
from app.model.loader import ModelLoader
from app.services.metadata_service import MetadataService
from app.services.prediction_service import PredictionRepository
from app.services.storage import StorageBackend


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def require_api_key(
    settings: Settings = Depends(get_app_settings),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")


def get_storage(request: Request) -> StorageBackend:
    return request.app.state.storage


def get_metadata_service(request: Request) -> MetadataService:
    return request.app.state.metadata_service


def get_prediction_repository(request: Request) -> PredictionRepository:
    return request.app.state.prediction_repository


def get_model_loader(request: Request) -> ModelLoader:
    return request.app.state.model_loader
