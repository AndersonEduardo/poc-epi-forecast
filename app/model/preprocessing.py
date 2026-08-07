from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

import pandas as pd

TIME_COLUMN = "data"
NORTH_REGION_COLUMNS = ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]


@dataclass(frozen=True)
class EpidemiologicalSeries:
    dataframe: pd.DataFrame
    time_col: str
    value_cols: list[str]

    def __len__(self) -> int:
        return len(self.dataframe)


def parse_epidemiological_csv(data: bytes) -> EpidemiologicalSeries:
    try:
        dataframe = pd.read_csv(BytesIO(data))
    except Exception as exc:
        raise ValueError("CSV could not be parsed") from exc

    if dataframe.empty:
        raise ValueError("CSV must include at least one observation")

    required = {TIME_COLUMN, *NORTH_REGION_COLUMNS}
    missing = required.difference(dataframe.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

    parsed = dataframe[[TIME_COLUMN, *NORTH_REGION_COLUMNS]].copy()
    parsed[TIME_COLUMN] = pd.to_datetime(parsed[TIME_COLUMN], errors="coerce")
    if parsed[TIME_COLUMN].isna().any():
        raise ValueError("CSV has invalid values in data column")

    for column in NORTH_REGION_COLUMNS:
        parsed[column] = pd.to_numeric(parsed[column], errors="coerce")
    if parsed[NORTH_REGION_COLUMNS].isna().any().any():
        raise ValueError("CSV has invalid numeric values")

    parsed = parsed.sort_values(TIME_COLUMN).reset_index(drop=True)
    return EpidemiologicalSeries(dataframe=parsed, time_col=TIME_COLUMN, value_cols=list(NORTH_REGION_COLUMNS))
