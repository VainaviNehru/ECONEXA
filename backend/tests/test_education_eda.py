import pandas as pd

from app.data_science.education_eda import (
    education_distribution,
    education_indicator_summary,
    education_outlier_summary,
    education_time_series,
)


def test_education_summary() -> None:
    frame = pd.DataFrame({"ger": [20.0, 30.0, 40.0, None]})

    result = education_indicator_summary(frame, indicator="ger")

    assert result["count"] == 3
    assert result["missing"] == 1
    assert result["median"] == 30.0
    assert result["q1"] == 25.0
    assert result["q3"] == 35.0


def test_education_distribution_and_time_series() -> None:
    frame = pd.DataFrame({
        "geography": ["India", "India", "Kerala", "Kerala"],
        "category": ["All", "All", "All", "All"],
        "academic_year": ["2022-23", "2023-24", "2022-23", "2023-24"],
        "ger": [29.5, 30.0, 49.1, 52.3],
    })

    by_geography = education_distribution(
        frame,
        indicator="ger",
        group_column="geography",
    )
    series = education_time_series(frame, indicator="ger")

    assert len(by_geography) == 2
    assert len(series) == 2


def test_iqr_outlier_summary() -> None:
    frame = pd.DataFrame({"gpi": [1.0, 1.1, 1.2, 1.1, 5.0]})

    result = education_outlier_summary(frame, indicator="gpi")

    assert result["method"] == "IQR"
    assert result["outlier_count"] == 1


def test_empty_education_eda_frame_can_be_built() -> None:
    from app.api.v1.routes.eda import _education_frame

    frame = _education_frame([])

    assert frame.empty
    assert "ger" in frame.columns
    assert "gpi" in frame.columns


def test_education_summary_single_observation_returns_none_dispersion_and_filters_inf() -> None:
    single = pd.DataFrame({"ger": [31.5, float("inf")]})

    result = education_indicator_summary(single, indicator="ger")

    assert result["count"] == 1
    assert result["mean"] == 31.5
    assert result["std"] is None
    assert result["variance"] is None
    assert result["skewness"] is None
    assert result["kurtosis"] is None
