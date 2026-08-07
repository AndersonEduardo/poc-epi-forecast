from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Settings
from app.model.inference import DartsNBeatsForecaster
from app.model.loader import ModelLoader
from app.model.preprocessing import parse_epidemiological_csv
from app.schemas.prediction import Prediction, PredictionInput, PredictionProcessing
from app.services.storage import build_storage
from app.utils import make_id, utc_now_iso


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Darts/N-BEATS forecast inference.")
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()

    settings = Settings(scheduler_enabled=False)
    series = parse_epidemiological_csv(args.input.read_bytes())
    storage = build_storage(settings)
    loader = ModelLoader(settings, storage)
    loader.ensure_loaded()
    forecast = DartsNBeatsForecaster(settings, loader).predict(series)
    prediction = Prediction(
        prediction_id=make_id("pred"),
        job_id="local",
        dataset_id="local",
        model=loader.info,
        input=PredictionInput(
            epidemiological_event="local",
            geographic_scope="local",
            reference_end=series.dataframe[series.time_col].max().date().isoformat(),
            observations=len(series),
        ),
        generated_at=utc_now_iso(),
        forecast=forecast,
        processing=PredictionProcessing(duration_ms=0, input_schema_version=settings.input_schema_version, warnings=[]),
    )
    print(json.dumps(prediction.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
