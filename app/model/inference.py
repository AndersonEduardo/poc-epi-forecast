from __future__ import annotations

from datetime import timedelta

from app.config import Settings
from app.model.preprocessing import Observation
from app.schemas.prediction import ForecastPoint


class DeterministicBaselineForecaster:
    def __init__(self, settings: Settings):
        self.settings = settings

    def predict(self, observations: list[Observation]) -> list[ForecastPoint]:
        horizon = self.settings.forecast_horizon
        last = observations[-1]
        recent = observations[-min(4, len(observations)) :]
        if len(recent) == 1:
            trend = 0.0
        else:
            trend = (recent[-1].cases - recent[0].cases) / (len(recent) - 1)

        forecast: list[ForecastPoint] = []
        for step in range(1, horizon + 1):
            estimate = max(0.0, last.cases + trend * step)
            forecast.append(
                ForecastPoint(
                    date=(last.date + timedelta(days=7 * step)).isoformat(),
                    point_estimate=round(estimate, 2),
                )
            )
        return forecast
