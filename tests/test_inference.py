import pandas as pd

from app.model.inference import _forecast_points


class FakeForecast:
    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(
            {"RO": [1.2345678], "AC": [2.0]},
            index=pd.to_datetime(["2026-06-01"]),
        )


def test_forecast_points_include_series_components() -> None:
    forecast = _forecast_points(FakeForecast())

    assert [point.series for point in forecast] == ["RO", "AC"]
    assert [point.point_estimate for point in forecast] == [1.234568, 2.0]
    assert [point.date for point in forecast] == ["2026-06-01", "2026-06-01"]
