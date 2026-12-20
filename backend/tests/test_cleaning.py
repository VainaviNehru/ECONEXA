import pandas as pd

from app.pipelines.processing.cleaning import (
    normalize_academic_year,
    normalize_column_names,
    normalize_nullable_decimal,
    normalize_state_name,
    trim_string_columns,
)


def test_cleaning_normalizes_names_and_trims_strings() -> None:
    frame = pd.DataFrame({" State Name ": [" Maharashtra ", "Delhi"], "State-Code": ["MH", "DL"]})

    frame = normalize_column_names(frame)
    frame = trim_string_columns(frame)

    assert list(frame.columns) == ["state_name", "state_code"]
    assert frame["state_name"].tolist() == ["Maharashtra", "Delhi"]


def test_missing_markers_are_not_converted_to_zero(tmp_path) -> None:
    assert normalize_nullable_decimal("-") is None
    assert normalize_nullable_decimal("  ") is None
    assert normalize_nullable_decimal("28.9") == 28.9
    assert normalize_academic_year("2023/24") == "2023-24"


def test_geography_mapping(tmp_path) -> None:
    mapping = tmp_path / "states.json"
    mapping.write_text(
        '{"A & N Islands":"Andaman and Nicobar Islands"}',
        encoding="utf-8",
    )

    assert normalize_state_name("A & N Islands", mapping) == "Andaman and Nicobar Islands"
