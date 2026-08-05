from __future__ import annotations

import csv
from datetime import date
from io import StringIO

from pydantic import BaseModel


class Observation(BaseModel):
    date: date
    cases: float


def parse_epidemiological_csv(data: bytes) -> list[Observation]:
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV must include a header row")
    required = {"date", "cases"}
    missing = required.difference(reader.fieldnames)
    if missing:
        raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

    observations: list[Observation] = []
    for line_number, row in enumerate(reader, start=2):
        raw_date = (row.get("date") or "").strip()
        raw_cases = (row.get("cases") or "").strip()
        if not raw_date or not raw_cases:
            raise ValueError(f"CSV has empty date or cases at line {line_number}")
        try:
            observations.append(Observation(date=date.fromisoformat(raw_date), cases=float(raw_cases)))
        except ValueError as exc:
            raise ValueError(f"CSV has invalid values at line {line_number}") from exc

    if not observations:
        raise ValueError("CSV must include at least one observation")
    return sorted(observations, key=lambda item: item.date)
