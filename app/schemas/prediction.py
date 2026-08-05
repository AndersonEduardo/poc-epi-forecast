from pydantic import BaseModel


class ForecastPoint(BaseModel):
    date: str
    point_estimate: float


class ModelInfo(BaseModel):
    model_id: str
    forecast_horizon: int
    git_commit: str | None = None


class PredictionInput(BaseModel):
    epidemiological_event: str
    geographic_scope: str
    reference_end: str
    observations: int


class PredictionProcessing(BaseModel):
    duration_ms: int
    input_schema_version: str
    warnings: list[str] = []


class Prediction(BaseModel):
    prediction_id: str
    job_id: str
    dataset_id: str
    model: ModelInfo
    input: PredictionInput
    generated_at: str
    forecast: list[ForecastPoint]
    processing: PredictionProcessing
