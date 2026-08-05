from pathlib import Path

from app.config import Settings
from app.model.inference import DeterministicBaselineForecaster
from app.model.preprocessing import parse_epidemiological_csv


def test_baseline_forecast_is_deterministic() -> None:
    observations = parse_epidemiological_csv((Path(__file__).parent / "fixtures" / "reference_input.csv").read_bytes())
    forecaster = DeterministicBaselineForecaster(Settings(forecast_horizon=3, scheduler_enabled=False))

    forecast = forecaster.predict(observations)

    assert [point.point_estimate for point in forecast] == [152.0, 162.0, 172.0]
    assert [point.date for point in forecast] == ["2026-06-07", "2026-06-14", "2026-06-21"]
