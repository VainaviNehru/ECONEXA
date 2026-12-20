import pandas as pd

from app.data_science.trends import kendall_trend, linear_trend, time_series_summary


def test_time_series_summary() -> None:
    frame = pd.DataFrame({
        "period": [2023, 2024, 2025],
        "unemployment_rate": [8.0, 7.0, 6.0],
    })

    result = time_series_summary(
        frame,
        period_column="period",
        value_column="unemployment_rate",
        moving_average_window=2,
    )

    assert result["period_change"].tolist()[1:] == [-1.0, -1.0]
    assert result["moving_average"].tolist() == [8.0, 7.5, 6.5]


def test_linear_and_kendall_trends() -> None:
    frame = pd.DataFrame({
        "period": [2021, 2022, 2023, 2024],
        "employment": [100.0, 110.0, 120.0, 130.0],
    })

    linear = linear_trend(
        frame,
        period_column="period",
        value_column="employment",
    )
    kendall = kendall_trend(
        frame,
        period_column="period",
        value_column="employment",
    )

    assert linear["slope"] == 10.0
    assert linear["p_value"] < 0.05
    assert kendall["tau"] == 1.0
