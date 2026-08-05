from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_prediction_repository, require_api_key
from app.schemas.prediction import Prediction
from app.services.prediction_service import PredictionRepository

router = APIRouter(prefix="/predictions", tags=["predictions"], dependencies=[Depends(require_api_key)])


@router.get("/latest", response_model=Prediction)
def latest_prediction(repository: PredictionRepository = Depends(get_prediction_repository)) -> Prediction:
    prediction = repository.latest()
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction


@router.get("/{prediction_id}", response_model=Prediction)
def get_prediction(
    prediction_id: str,
    repository: PredictionRepository = Depends(get_prediction_repository),
) -> Prediction:
    prediction = repository.get(prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction
