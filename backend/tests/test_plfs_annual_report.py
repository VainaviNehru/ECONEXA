from pathlib import Path

import pandas as pd
import pytest

from app.pipelines.processing.plfs_annual_report import (
    RATE_COLUMNS,
    VALUE_COLUMNS,
    _geography,
    _parse_numeric_row,
    extract_plfs_annual_estimates,
    load_plfs_state_codes,
    validate_plfs_estimates,
)


def _valid_frame() -> pd.DataFrame:
    row = {column: None for column in VALUE_COLUMNS}
    row.update(
        {
            "geography_name": "Example State",
            "state_code": "01",
            "geography_level": "state_or_ut",
            "age_group": "all ages",
            "rural_urban": "all",
            "gender": "person",
            "period": "2025",
            "unit": "percent",
            "participation_rate": 45.0,
            "employment_to_population_ratio": 43.0,
            "unemployment_rate": 4.0,
            "source_page_lfpr": 142,
            "source_page_wpr": 147,
            "source_page_ur": 152,
        }
    )
    return pd.DataFrame([row])


def test_fixed_width_table_row_parser_keeps_missing_cells() -> None:
    parsed = _parse_numeric_row(
        "Example State 45.0 - 44.0 43.0 41.0 42.0 44.0 42.0 43.0"
    )

    assert parsed == (
        "Example State",
        [45.0, None, 44.0, 43.0, 41.0, 42.0, 44.0, 42.0, 43.0],
    )


def test_report_geography_alias_maps_to_official_state_code() -> None:
    codes = {
        "andaman and nicobar islands": ("35", "Andaman and Nicobar Islands"),
    }

    assert _geography("Andaman & N. Island", codes, page_number=142) == (
        "Andaman and Nicobar Islands",
        "35",
        "state_or_ut",
    )


def test_missing_estimates_are_reported_and_retained() -> None:
    frame = _valid_frame()
    frame.loc[0, "unemployment_rate"] = None

    report = validate_plfs_estimates(frame)

    assert report["status"] == "Warning"
    assert report["missing_value_counts"]["unemployment_rate"] == 1
    assert len(frame) == 1


@pytest.mark.parametrize(
    "column",
    RATE_COLUMNS,
)
def test_percentage_validation_rejects_out_of_range_values(column: str) -> None:
    frame = _valid_frame()
    frame.loc[0, column] = 100.1

    report = validate_plfs_estimates(frame)

    assert report["status"] == "Failed"
    assert report["out_of_range_counts"][column] == 1


def test_duplicate_analytical_key_fails_validation() -> None:
    frame = pd.concat([_valid_frame(), _valid_frame()], ignore_index=True)

    report = validate_plfs_estimates(frame)

    assert report["status"] == "Failed"
    assert report["duplicate_key_rows"] == 2


def test_acquired_report_extracts_actual_published_estimates() -> None:
    root = Path(__file__).resolve().parents[2]
    report_path = root / "data" / "raw" / "plfs_annual_report_2025.pdf"
    state_codes_path = (
        root
        / "data"
        / "raw"
        / "plfs_2025_support"
        / "Indian_States_and_UTs_CodeName.xlsx"
    )
    if not report_path.is_file() or not state_codes_path.is_file():
        pytest.skip("Official PLFS 2025 source files are not available in this checkout")

    frame = extract_plfs_annual_estimates(
        report_path=report_path,
        state_codes=load_plfs_state_codes(state_codes_path),
    )
    result = frame.loc[
        (frame["geography_name"] == "Andhra Pradesh")
        & (frame["age_group"] == "all ages")
        & (frame["rural_urban"] == "all")
        & (frame["gender"] == "person")
    ].iloc[0]

    assert len(frame) == 1296
    assert frame["geography_name"].nunique() == 36
    assert result["participation_rate"] == 48.6
    assert result["employment_to_population_ratio"] == 46.5
    assert result["unemployment_rate"] == 4.2
    assert validate_plfs_estimates(frame)["status"] == "Passed"
