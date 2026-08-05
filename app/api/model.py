from fastapi import APIRouter, Depends

from app.api.dependencies import get_model_loader
from app.model.loader import ModelLoader
from app.schemas.prediction import ModelInfo

router = APIRouter(prefix="/model", tags=["model"])


@router.get("/info", response_model=ModelInfo)
def model_info(model_loader: ModelLoader = Depends(get_model_loader)) -> ModelInfo:
    return model_loader.info
