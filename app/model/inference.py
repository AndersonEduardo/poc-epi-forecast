from __future__ import annotations

from typing import Any

from darts import TimeSeries

from app.config import Settings
from app.model.loader import ModelLoader
from app.model.preprocessing import EpidemiologicalSeries
from app.schemas.prediction import ForecastPoint


class DartsNBeatsForecaster:
    def __init__(self, settings: Settings, model_loader: ModelLoader):
        self.settings = settings
        self.model_loader = model_loader

    def predict(self, series: EpidemiologicalSeries) -> list[ForecastPoint]:
        self.model_loader.ensure_loaded()
        model = self.model_loader.model
        scaler = self.model_loader.scaler
        if model is None or scaler is None:
            raise RuntimeError("Model artifacts are not loaded")

        darts_series = TimeSeries.from_dataframe(
            series.dataframe,
            time_col=series.time_col,
            value_cols=series.value_cols,
        ).astype("float32")
        scaled_series = scaler.transform(darts_series)
        forecast_scaled = model.predict(n=self.settings.forecast_horizon, series=scaled_series)
        forecast = scaler.inverse_transform(forecast_scaled)
        return _forecast_points(forecast)


def _forecast_points(forecast: Any) -> list[ForecastPoint]:
    dataframe = forecast.to_dataframe() if hasattr(forecast, "to_dataframe") else forecast.pd_dataframe()
    points: list[ForecastPoint] = []
    for timestamp, row in dataframe.iterrows():
        date = timestamp.date().isoformat() if hasattr(timestamp, "date") else str(timestamp)
        for component, value in row.items():
            points.append(
                ForecastPoint(
                    date=date,
                    series=str(component),
                    point_estimate=round(float(value), 6),
                )
            )
    return points
