from pathlib import Path

import pytest

from app.model.preprocessing import parse_epidemiological_csv

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_valid_csv() -> None:
    observations = parse_epidemiological_csv((FIXTURES / "reference_input.csv").read_bytes())

    assert len(observations) == 5
    assert observations[-1].cases == 142


def test_parse_rejects_missing_cases_column() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        parse_epidemiological_csv((FIXTURES / "invalid_missing_cases.csv").read_bytes())
