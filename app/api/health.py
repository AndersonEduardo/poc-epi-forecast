from fastapi import APIRouter, Depends

from app.api.dependencies import get_model_loader, get_storage
from app.model.loader import ModelLoader
from app.services.storage import StorageBackend

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(
    storage: StorageBackend = Depends(get_storage),
    model_loader: ModelLoader = Depends(get_model_loader),
) -> dict[str, bool | str]:
    storage_accessible = storage.health_check()
    ready_status = model_loader.loaded and storage_accessible
    return {
        "status": "ready" if ready_status else "not_ready",
        "storage": storage_accessible,
        "model_loaded": model_loader.loaded,
    }
