from pathlib import Path

import pytest

from app.model.preprocessing import parse_epidemiological_csv

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_valid_csv() -> None:
    series = parse_epidemiological_csv((FIXTURES / "reference_input.csv").read_bytes())

    assert len(series) == 5
    assert series.time_col == "data"
    assert series.value_cols == ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]
    assert series.dataframe.iloc[-1]["TO"] == 7.8


def test_parse_rejects_missing_required_column() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        parse_epidemiological_csv((FIXTURES / "invalid_missing_cases.csv").read_bytes())
