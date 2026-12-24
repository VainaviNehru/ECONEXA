import pandas as pd

from app.ml.clustering import cluster_regions
from app.ml.forecasting import chronological_forecast_backtest
from app.ml.regression import compare_employment_regression


def test_chronological_forecast_backtest() -> None:
    frame = pd.DataFrame({
        "period": [2021, 2022, 2023, 2024, 2025, 2026],
        "employment": [100.0, 110.0, 120.0, 130.0, 140.0, 150.0],
    })

    result = chronological_forecast_backtest(
        frame,
        period_column="period",
        value_column="employment",
    )

    assert result["validation"] == "chronological holdout"
    assert result["train_size"] == 4
    assert result["linear_trend"]["mae"] == 0.0
    assert result["linear_trend"]["mape"] == 0.0
    assert result["baseline"]["mape"] is not None


def test_region_clustering() -> None:
    frame = pd.DataFrame({
        "region": ["A", "B", "C", "D", "E", "F"],
        "employment": [10, 20, 30, 40, 50, 60],
        "participation": [50, 55, 60, 65, 70, 75],
    })

    result = cluster_regions(
        frame,
        feature_columns=["employment", "participation"],
        region_column="region",
        cluster_count=2,
    )

    assert len(result["assignments"]) == 6
    assert isinstance(result["silhouette_score"], float)
    assert isinstance(result["davies_bouldin_score"], float)
    assert result["davies_bouldin_score"] >= 0.0
    assert isinstance(result["calinski_harabasz_score"], float)
    assert result["calinski_harabasz_score"] > 0.0


def test_employment_regression_comparison() -> None:
    frame = pd.DataFrame({
        "employment": [100 + index * 2 for index in range(12)],
        "participation": [50 + index for index in range(12)],
    })

    result = compare_employment_regression(
        frame,
        target_column="employment",
        predictor_columns=["participation"],
    )

    assert "linear" in result
    assert "ridge" in result
