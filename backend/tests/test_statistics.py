from math import sqrt

import pandas as pd
import pytest
from scipy import stats as scipy_stats

from app.data_science.eda import descriptive_summary
from app.data_science.hypothesis_testing import (
    holm_adjust,
    paired_t_hypothesis,
    repeated_measures_hypothesis,
)
from app.data_science.statistics import (
    correlation_matrix,
    descriptive_statistics,
    frequency_distribution,
    histogram_summary,
    mean_confidence_interval,
    median_confidence_interval,
    ols_regression,
    paired_education_association,
    paired_effect_size,
    paired_mean_difference,
    welch_t_test,
    weighted_mean,
)


def test_descriptive_summary_and_correlation() -> None:
    frame = pd.DataFrame({"employment": [100, 120, 130], "participation": [60, 65, 70]})

    summary = descriptive_summary(frame)
    correlations = correlation_matrix(frame)

    assert summary["employment"]["count"] == 3
    assert summary["employment"]["mean"] == 116.66666666666667
    assert abs(correlations["employment"]["participation"] - 0.9819805060619657) < 1e-12


def test_welch_t_test_and_mean_interval() -> None:
    first = pd.Series([100, 102, 101, 103])
    second = pd.Series([90, 91, 92, 89])

    test = welch_t_test(first, second)
    interval = mean_confidence_interval(first)

    assert test.method == "Welch two-sample t-test"
    assert test.p_value < 0.05
    assert interval.confidence_low < interval.statistic < interval.confidence_high


def test_ols_regression_returns_coefficients() -> None:
    frame = pd.DataFrame({
        "employment": [100, 110, 120, 130, 140],
        "participation": [50, 55, 60, 65, 70],
    })

    result = ols_regression(frame, target="employment", predictors=["participation"])

    assert result["observations"] == 5
    assert result["r_squared"] == 1.0
    assert "participation" in result["coefficients"]


def test_descriptive_statistics_uses_sample_dispersion_and_retains_missing_counts() -> None:
    summary = descriptive_statistics(pd.Series([1.0, 2.0, 3.0, 4.0, None, float("inf")]))

    assert summary["count"] == 4
    assert summary["missing"] == 1
    assert summary["non_finite"] == 1
    assert summary["mean"] == 2.5
    assert summary["median"] == 2.5
    assert summary["variance"] == 5 / 3
    assert abs(summary["standard_deviation"] - (5 / 3) ** 0.5) < 1e-12
    assert summary["q1"] == 1.75
    assert summary["q3"] == 3.25
    assert summary["mode"] is None


def test_confidence_interval_matches_independent_t_formula() -> None:
    values = pd.Series([2.0, 4.0, 6.0, 8.0])

    result = mean_confidence_interval(values, confidence=0.95)
    expected_mean = 5.0
    expected_se = values.std(ddof=1) / (len(values) ** 0.5)
    expected_margin = 3.182446305 * expected_se

    assert result.statistic == expected_mean
    assert result.standard_error == expected_se
    assert result.sample_size == 4
    assert abs(result.confidence_low - (expected_mean - expected_margin)) < 1e-7
    assert abs(result.confidence_high - (expected_mean + expected_margin)) < 1e-7
    assert result.p_value is None


def test_median_interval_uses_exact_order_statistics_or_reports_unattainable_level() -> None:
    result = median_confidence_interval(pd.Series(range(1, 25)))
    insufficient = median_confidence_interval(pd.Series([1.0, 2.0, 3.0]))

    assert result["sample_size"] == 24
    assert result["estimate"] == 12.5
    assert result["lower"] == 7.0
    assert result["upper"] == 18.0
    assert result["attainable_coverage"] >= 0.95
    assert insufficient["lower"] is None
    assert insufficient["upper"] is None
    assert insufficient["attainable_coverage"] < 0.95


def test_paired_education_association_matches_independent_correlation() -> None:
    frame = pd.DataFrame(
        {
            "gpi": [0.9, 1.0, 1.1, 1.2, 1.3, 1.4, None],
            "ger": [20.0, 25.0, 24.0, 32.0, 30.0, 38.0, 40.0],
        }
    )
    expected = scipy_stats.pearsonr(frame["gpi"].iloc[:6], frame["ger"].iloc[:6])

    result = paired_education_association(frame)

    assert result["sample_size"] == 6
    assert abs(result["correlations"]["pearson"]["coefficient"] - expected.statistic) < 1e-12
    assert abs(result["correlations"]["pearson"]["p_value"] - expected.pvalue) < 1e-12
    assert result["regression"]["observations"] == 6
    assert result["regression"]["diagnostics"]["multicollinearity"].startswith(
        "Not applicable"
    )
    assert result["inference_scope"] == "exploratory_cross_sectional_geography_association"


def test_weighted_mean_and_histogram() -> None:
    values = pd.Series([0.0, 10.0])
    weights = pd.Series([1.0, 3.0])

    assert values.mean() == 5.0
    assert weighted_mean(values, weights) == 7.5
    histogram = histogram_summary(values, bins=2)
    assert histogram["count"] == 2
    assert sum(item["count"] for item in histogram["bins"]) == 2


def test_frequency_distribution_counts_categories_and_missing_values() -> None:
    result = frequency_distribution(pd.Series(["Female", "Male", "Female", None]))

    assert result["total"] == 3
    assert result["missing"] == 1
    assert result["categories"][0]["value"] == "Female"
    assert result["categories"][0]["count"] == 2
    assert abs(result["categories"][0]["percentage"] - 200 / 3) < 1e-12
    assert result["categories"][1]["value"] == "Male"
    assert result["categories"][1]["count"] == 1
    assert abs(result["categories"][1]["percentage"] - 100 / 3) < 1e-12


def test_paired_comparison_uses_matched_geography_rows() -> None:
    first = pd.Series([12.0, 18.0, 24.0], index=["A", "B", "C"])
    second = pd.Series([10.0, 15.0, 20.0], index=["A", "B", "C"])

    result = paired_mean_difference(first, second)

    assert result.sample_size == 3
    assert result.statistic == 3.0
    assert result.confidence_low < result.statistic < result.confidence_high
    assert paired_effect_size(first, second) == 3.0


def test_holm_adjustment_matches_independent_calculation() -> None:
    result = holm_adjust([0.01, 0.04, 0.03])

    assert [item["p_value_adjusted"] for item in result] == [0.03, 0.06, 0.06]
    assert [item["reject_null"] for item in result] == [True, False, False]


@pytest.mark.parametrize("p_values", [[-0.1], [1.1], [float("nan")], [float("inf")]])
def test_holm_adjustment_rejects_invalid_p_values(p_values: list[float]) -> None:
    with pytest.raises(ValueError, match="p-values"):
        holm_adjust(p_values)


def test_paired_t_hypothesis_matches_scipy_and_reports_missing_pairs() -> None:
    first = pd.Series([10.0, 12.0, 15.0, float("inf")], index=["A", "B", "C", "D"])
    second = pd.Series([9.0, 10.0, None, 14.0], index=["A", "B", "C", "D"])

    result = paired_t_hypothesis(
        first,
        second,
        first_label="Female",
        second_label="Male",
    )
    expected = scipy_stats.ttest_rel([10.0, 12.0], [9.0, 10.0])
    expected_standard_error = sqrt(0.5) / sqrt(2)
    expected_margin = scipy_stats.t.ppf(0.975, df=1) * expected_standard_error

    assert result["sample_size"] == 2
    assert result["first_unmatched_count"] == 1
    assert result["second_unmatched_count"] == 1
    assert abs(result["test_statistic"] - expected.statistic) < 1e-12
    assert abs(result["p_value_raw"] - expected.pvalue) < 1e-12
    assert abs(result["standard_error"] - expected_standard_error) < 1e-12
    assert abs(
        result["confidence_interval"]["lower"] - (1.5 - expected_margin)
    ) < 1e-12
    assert abs(
        result["confidence_interval"]["upper"] - (1.5 + expected_margin)
    ) < 1e-12
    assert result["assumption_checks"]["survey_design"]["status"] == "unavailable"


def test_paired_t_hypothesis_handles_constant_difference_without_fake_p_value() -> None:
    result = paired_t_hypothesis(
        pd.Series([4.0, 5.0, 6.0]),
        pd.Series([1.0, 2.0, 3.0]),
        first_label="A",
        second_label="B",
    )

    assert result["effect_estimate"] == 3.0
    assert result["p_value_raw"] is None
    assert result["model_decision"] == "not_testable"


def test_repeated_measures_friedman_and_holm_match_independent_results() -> None:
    frame = pd.DataFrame(
        {
            "All": [10.0, 12.0, 11.0, 15.0],
            "SC": [8.0, 11.0, 9.0, 13.0],
            "ST": [6.0, 9.0, 8.0, 10.0],
        },
        index=["A", "B", "C", "D"],
    )

    result = repeated_measures_hypothesis(frame, factor_name="category")
    expected = scipy_stats.friedmanchisquare(
        frame["All"], frame["SC"], frame["ST"]
    )

    assert result["sample_size_complete_blocks"] == 4
    assert abs(result["test_statistic"] - expected.statistic) < 1e-12
    assert abs(result["p_value_raw"] - expected.pvalue) < 1e-12
    assert result["multiple_testing"]["method"] == "Holm-Bonferroni"
    assert result["multiple_testing"]["family_size"] == 3
    assert all(
        item["p_value_adjusted"] is not None
        for item in result["pairwise_results"]
    )


def test_repeated_measures_reports_missingness_without_imputing() -> None:
    frame = pd.DataFrame(
        {
            "A": [1.0, 2.0, None],
            "B": [2.0, None, 4.0],
            "C": [3.0, 4.0, 5.0],
        }
    )

    result = repeated_measures_hypothesis(frame, factor_name="period")

    assert result["sample_size_complete_blocks"] == 1
    assert result["missing_by_group"] == {"A": 1, "B": 1, "C": 0}
    assert result["p_value_raw"] is None
    assert result["model_decision"] == "not_testable"


def test_repeated_measures_constant_differences_return_all_pairwise_results() -> None:
    frame = pd.DataFrame(
        {
            "A": [10.0, 20.0, 30.0],
            "B": [10.0, 20.0, 30.0],
            "C": [10.0, 20.0, 30.0],
        }
    )

    result = repeated_measures_hypothesis(frame, factor_name="category")

    assert result["p_value_raw"] == 1.0
    assert len(result["pairwise_results"]) == 3
    assert all(item["p_value_adjusted"] == 1.0 for item in result["pairwise_results"])
    assert result["multiple_testing"]["family_size"] == 3


def test_hypothesis_services_validate_alpha() -> None:
    with pytest.raises(ValueError, match="alpha"):
        paired_t_hypothesis(
            pd.Series([1.0, 2.0]),
            pd.Series([2.0, 3.0]),
            first_label="A",
            second_label="B",
            alpha=1,
        )
    with pytest.raises(ValueError, match="alpha"):
        repeated_measures_hypothesis(
            pd.DataFrame({"A": [1], "B": [2], "C": [3]}),
            factor_name="group",
            alpha=0,
        )


def test_mean_confidence_interval_handles_constant_values_without_nan() -> None:
    result = mean_confidence_interval(pd.Series([12.5, 12.5, 12.5]))

    assert result.statistic == 12.5
    assert result.standard_error == 0.0
    assert result.confidence_low == 12.5
    assert result.confidence_high == 12.5


def test_ols_regression_rejects_constant_predictor() -> None:
    frame = pd.DataFrame(
        {
            "employment": [10.0, 20.0, 30.0, 40.0, 50.0],
            "constant_predictor": [2.0, 2.0, 2.0, 2.0, 2.0],
        }
    )

    with pytest.raises(ValueError, match="Predictors must vary"):
        ols_regression(
            frame,
            target="employment",
            predictors=["constant_predictor"],
        )


def test_repeated_measures_distinguishes_small_nonzero_differences_around_100() -> None:
    frame = pd.DataFrame(
        {
            "A": [100.0, 100.0, 100.0],
            "B": [100.0005, 100.0005, 100.0005],
            "C": [100.001, 100.001, 100.001],
        }
    )

    result = repeated_measures_hypothesis(frame, factor_name="year")

    assert result["test_statistic"] == pytest.approx(6.0)
    assert result["p_value_raw"] is not None
    assert result["p_value_raw"] < 0.05
