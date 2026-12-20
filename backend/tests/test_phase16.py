import pandas as pd

from app.pipelines.processing.transformation import (
    calculate_female_male_ratio,
    calculate_gender_employment_gap,
)
from app.pipelines.processing.validation import validate_gpi, validate_ger


def test_gender_gap_uses_missing_values_not_zero() -> None:
    frame = pd.DataFrame({"female": [55.0, None], "male": [50.0, 48.0]})

    result = calculate_gender_employment_gap(
        frame,
        female_column="female",
        male_column="male",
    )

    assert result["gender_employment_gap"].iloc[0] == 5.0
    assert pd.isna(result["gender_employment_gap"].iloc[1])


def test_female_male_ratio_divides_by_male() -> None:
    frame = pd.DataFrame({"female": [60.0], "male": [50.0]})

    result = calculate_female_male_ratio(
        frame,
        female_column="female",
        male_column="male",
    )

    assert result["female_male_ratio"].tolist() == [1.2]


def test_gpi_quality_status() -> None:
    frame = pd.DataFrame({
        "source_id": ["test", "test"],
        "geography": ["India", "India"],
        "category": ["All", "All"],
        "academic_year": ["2023-24", "2023-24"],
        "gpi": [-0.1, None],
    })

    result = validate_gpi(frame)

    assert result.status == "Failed"
    assert any(issue.code == "NEGATIVE_GPI" for issue in result.issues)


def test_ger_quality_retains_missing_and_flags_over_100() -> None:
    frame = pd.DataFrame({
        "source_id": ["test", "test"],
        "geography": ["India", "India"],
        "category": ["All", "All"],
        "gender": ["Male", "Female"],
        "academic_year": ["2023-24", "2023-24"],
        "ger": [101.0, None],
    })

    result = validate_ger(frame)

    assert result.status == "Warning"
    assert any(issue.code == "GER_OVER_100" for issue in result.issues)
