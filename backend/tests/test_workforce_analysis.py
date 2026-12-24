import pytest
from scipy import stats

from app.data_science.workforce_analysis import (
    cluster_workforce_regions,
    compare_workforce_groups,
    workforce_indicator_correlations,
    workforce_outlier_summary,
)


def test_workforce_outlier_screen_flags_without_removing_observations() -> None:
    records = [
        {"geography": "A", "value": 1.0},
        {"geography": "B", "value": 2.0},
        {"geography": "C", "value": 2.0},
        {"geography": "D", "value": 100.0},
    ]

    result = workforce_outlier_summary(records)

    assert result["count"] == 4
    assert result["outlier_count"] == 1
    assert result["outliers"] == [
        {"geography": "D", "value": 100.0, "direction": "above"}
    ]
    assert "no source observations are removed" in result["interpretation"]


def test_group_comparison_uses_only_complete_geography_pairs() -> None:
    records = [
        {"geography_key": "A", "geography": "A", "group_value": "male", "indicator_value": 55.0},
        {"geography_key": "B", "geography": "B", "group_value": "male", "indicator_value": None},
        {"geography_key": "C", "geography": "C", "group_value": "male", "indicator_value": 60.0},
        {"geography_key": "A", "geography": "A", "group_value": "female", "indicator_value": 50.0},
        {"geography_key": "B", "geography": "B", "group_value": "female", "indicator_value": 52.0},
    ]

    result = compare_workforce_groups(
        records,
        dimension="gender",
        first_group="male",
        second_group="female",
    )

    assert result["matched_geographies"] == 1
    assert result["unmatched_geographies"] == 1
    assert result["missing_values"]["first_group"] == 1
    assert result["summary"]["mean"] == 5.0
    assert result["inferential_test"] is None
    assert {row["status"] for row in result["records"]} == {
        "matched",
        "indicator_value_missing",
        "group_missing",
    }


def test_group_comparison_rejects_duplicate_geography_keys() -> None:
    records = [
        {"geography_key": "A", "geography": "A", "group_value": "male", "indicator_value": 50.0},
        {"geography_key": "A", "geography": "A", "group_value": "male", "indicator_value": 51.0},
        {"geography_key": "A", "geography": "A", "group_value": "female", "indicator_value": 45.0},
    ]

    with pytest.raises(ValueError, match="Duplicate geography"):
        compare_workforce_groups(
            records,
            dimension="gender",
            first_group="male",
            second_group="female",
        )


def test_indicator_correlations_match_independent_complete_case_calculation() -> None:
    records = [
        {"geography_key": "A", "geography": "A", "lfpr": 40.0, "wpr": 38.0, "unemployment_rate": 5.0},
        {"geography_key": "B", "geography": "B", "lfpr": 50.0, "wpr": 47.0, "unemployment_rate": 6.0},
        {"geography_key": "C", "geography": "C", "lfpr": 60.0, "wpr": 55.0, "unemployment_rate": 8.0},
        {"geography_key": "D", "geography": "D", "lfpr": None, "wpr": 62.0, "unemployment_rate": 9.0},
    ]

    result = workforce_indicator_correlations(records)
    expected = stats.pearsonr([40.0, 50.0, 60.0], [38.0, 47.0, 55.0])

    assert result["geography_count"] == 4
    assert result["complete_geographies"] == 3
    assert result["missing_by_indicator"]["lfpr"] == 1
    assert abs(result["correlations"]["pearson"]["lfpr"]["wpr"] - expected.statistic) < 1e-12
    assert "p_value" not in result["correlations"]


def test_workforce_clustering_returns_actual_region_assignments_and_validation() -> None:
    records = [
        {"geography_key": "A", "geography": "A", "lfpr": 40.0, "wpr": 35.0, "unemployment_rate": 12.0},
        {"geography_key": "B", "geography": "B", "lfpr": 42.0, "wpr": 37.0, "unemployment_rate": 11.0},
        {"geography_key": "C", "geography": "C", "lfpr": 44.0, "wpr": 39.0, "unemployment_rate": 11.0},
        {"geography_key": "D", "geography": "D", "lfpr": 60.0, "wpr": 58.0, "unemployment_rate": 3.0},
        {"geography_key": "E", "geography": "E", "lfpr": 62.0, "wpr": 60.0, "unemployment_rate": 3.0},
        {"geography_key": "F", "geography": "F", "lfpr": 64.0, "wpr": 62.0, "unemployment_rate": 3.0},
    ]

    result = cluster_workforce_regions(records, cluster_count=2)

    assert result["complete_geographies"] == 6
    assert result["cluster_count"] == 2
    assert len(result["assignments"]) == 6
    assert 0 <= result["silhouette_score"] <= 1
    assert len(result["cluster_profiles"]) == 2
    assert sum(profile["geography_count"] for profile in result["cluster_profiles"]) == 6
    assert all(
        "mean_lfpr" in profile and "mean_wpr" in profile
        for profile in result["cluster_profiles"]
    )


def test_workforce_cluster_rejects_insufficient_complete_regions() -> None:
    records = [
        {
            "geography_key": "A",
            "geography": "A",
            "lfpr": 40.0,
            "wpr": 38.0,
            "unemployment_rate": 5.0,
        },
        {
            "geography_key": "B",
            "geography": "B",
            "lfpr": 50.0,
            "wpr": 47.0,
            "unemployment_rate": 6.0,
        },
    ]

    with pytest.raises(ValueError, match="Insufficient complete"):
        cluster_workforce_regions(records, cluster_count=2)
