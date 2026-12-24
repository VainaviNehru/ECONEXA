from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from app.data_science.statistics import (
    median_confidence_interval,
    paired_effect_size,
    paired_mean_difference,
)


def holm_adjust(
    p_values: list[float],
    *,
    alpha: float = 0.05,
) -> list[dict[str, float | bool]]:
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    if any(not np.isfinite(value) or not 0 <= value <= 1 for value in p_values):
        raise ValueError("p-values must be finite values between 0 and 1")
    if not p_values:
        return []

    order = np.argsort(p_values)
    adjusted = [0.0] * len(p_values)
    running_max = 0.0
    family_size = len(p_values)
    for rank, index in enumerate(order):
        adjusted_value = min(1.0, (family_size - rank) * p_values[index])
        running_max = max(running_max, adjusted_value)
        adjusted[index] = running_max

    return [
        {
            "p_value_raw": float(raw),
            "p_value_adjusted": float(corrected),
            "reject_null": bool(corrected < alpha),
        }
        for raw, corrected in zip(p_values, adjusted)
    ]


def paired_t_hypothesis(
    first: pd.Series,
    second: pd.Series,
    *,
    first_label: str,
    second_label: str,
    alpha: float = 0.05,
) -> dict[str, object]:
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")

    first_numeric = pd.to_numeric(first, errors="coerce").replace([np.inf, -np.inf], np.nan)
    second_numeric = pd.to_numeric(second, errors="coerce").replace([np.inf, -np.inf], np.nan)
    paired = pd.concat(
        [first_numeric.rename("first"), second_numeric.rename("second")],
        axis=1,
    )
    valid_pairs = paired.dropna()
    differences = valid_pairs["first"] - valid_pairs["second"]
    sample_size = len(valid_pairs)
    finite_first = int(first_numeric.notna().sum())
    finite_second = int(second_numeric.notna().sum())

    result: dict[str, object] = {
        "test": "Paired two-sided t-test",
        "null_hypothesis": f"The mean {first_label} minus {second_label} difference is zero.",
        "alternative_hypothesis": f"The mean {first_label} minus {second_label} difference is not zero.",
        "groups": {"first": first_label, "second": second_label},
        "alpha": alpha,
        "sample_size": sample_size,
        "first_valid_count": finite_first,
        "second_valid_count": finite_second,
        "first_unmatched_count": max(0, finite_first - sample_size),
        "second_unmatched_count": max(0, finite_second - sample_size),
        "effect_estimate": None,
        "test_statistic": None,
        "degrees_of_freedom": None,
        "standard_error": None,
        "p_value_raw": None,
        "p_value_adjusted": None,
        "confidence_interval": None,
        "confidence_interval_note": None,
        "effect_size": None,
        "model_decision": "not_testable",
        "assumption_checks": {},
        "interpretation": "Insufficient matched observations to test the stated hypothesis.",
        "inference_scope": "exploratory_geography_level_only",
    }

    if sample_size < 2:
        result["assumption_checks"] = {
            "matched_pairs": {"status": "fail", "required": 2, "observed": sample_size}
        }
        return result
    if differences.nunique() < 2:
        result["assumption_checks"] = {
            "matched_pairs": {"status": "pass", "observed": sample_size},
            "difference_variance": {
                "status": "not_testable",
                "reason": "Paired differences have zero variance.",
            },
            "geography_independence": {
                "status": "not_assessed",
                "reason": "Independence across states/UTs cannot be verified from these aggregate records.",
            },
        }
        result["effect_estimate"] = float(differences.mean())
        result["interpretation"] = (
            "The paired differences are constant; the t statistic and p-value are not estimable."
        )
        return result

    normality: dict[str, object]
    if 3 <= sample_size <= 5000:
        shapiro = stats.shapiro(differences.to_numpy(dtype=float))
        normality = {
            "test": "Shapiro-Wilk on paired differences",
            "status": "pass" if shapiro.pvalue >= alpha else "warning",
            "statistic": float(shapiro.statistic),
            "p_value": float(shapiro.pvalue),
            "criterion": f"p >= alpha ({alpha})",
        }
    else:
        normality = {
            "test": "Shapiro-Wilk on paired differences",
            "status": "not_testable",
            "reason": "Shapiro-Wilk is reported only for 3 to 5,000 matched pairs.",
        }

    interval = paired_mean_difference(
        valid_pairs["first"],
        valid_pairs["second"],
        confidence=1 - alpha,
    )
    effect_size = paired_effect_size(valid_pairs["first"], valid_pairs["second"])
    p_value = interval.p_value
    model_decision = (
        "reject_null_under_paired_t_model"
        if p_value is not None and p_value < alpha
        else "fail_to_reject_null_under_paired_t_model"
    )
    result.update(
        {
            "effect_estimate": interval.statistic,
            "test_statistic": (
                float(interval.statistic / interval.standard_error)
                if interval.standard_error
                else None
            ),
            "degrees_of_freedom": interval.degrees_of_freedom,
            "standard_error": interval.standard_error,
            "p_value_raw": p_value,
            "confidence_interval": {
                "confidence_level": 1 - alpha,
                "lower": interval.confidence_low,
                "upper": interval.confidence_high,
            },
            "effect_size": {
                "name": "Cohen's dz",
                "value": effect_size,
            },
            "model_decision": model_decision,
            "assumption_checks": {
                "matched_pairs": {"status": "pass", "observed": sample_size},
                "difference_normality": normality,
                "geography_independence": {
                    "status": "not_assessed",
                    "reason": "Independence across states/UTs cannot be verified; spatial dependence may remain.",
                },
                "survey_design": {
                    "status": "unavailable",
                    "reason": "No survey weights, strata, or PSU fields are present.",
                },
            },
            "interpretation": (
                "The reported p-value is an exploratory paired-t model result for observed "
                "geography-level values. It is not survey-adjusted or nationally representative."
            ),
        }
    )
    return result


def repeated_measures_hypothesis(
    wide: pd.DataFrame,
    *,
    factor_name: str,
    alpha: float = 0.05,
) -> dict[str, object]:
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    if wide.shape[1] < 3:
        raise ValueError("At least three repeated groups are required for the omnibus test")

    numeric = wide.apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    groups = list(numeric.columns)
    complete = numeric.dropna(subset=groups)
    missing_by_group = {
        str(group): int(numeric[group].isna().sum())
        for group in groups
    }
    response: dict[str, object] = {
        "test": "Friedman repeated-measures test",
        "null_hypothesis": f"The distributions of GER are the same across all observed {factor_name} groups.",
        "alternative_hypothesis": f"At least one observed {factor_name} group differs.",
        "factor": factor_name,
        "groups": [str(group) for group in groups],
        "alpha": alpha,
        "sample_size_complete_blocks": int(len(complete)),
        "missing_by_group": missing_by_group,
        "test_statistic": None,
        "degrees_of_freedom": len(groups) - 1,
        "p_value_raw": None,
        "confidence_interval": None,
        "confidence_interval_note": (
            "The Friedman omnibus test has no interval; pairwise median effects include "
            "an exact order-statistic interval when the requested coverage is attainable."
        ),
        "kendalls_w": None,
        "model_decision": "not_testable",
        "pairwise_method": "Two-sided Wilcoxon signed-rank; Holm-Bonferroni adjusted p-values.",
        "multiple_testing_scope": (
            "Holm correction applies within the available pairwise family only; "
            "separate hypotheses or API requests are not globally adjusted."
        ),
        "pairwise_results": [],
        "assumption_checks": {
            "repeated_measure_blocks": {
                "status": "pass" if len(complete) >= 2 else "fail",
                "complete_blocks": int(len(complete)),
            },
            "independence_between_geographies": {
                "status": "not_assessed",
                "reason": "Independence across states/UTs cannot be verified; spatial dependence may remain.",
            },
            "survey_design": {
                "status": "unavailable",
                "reason": "No survey weights, strata, or PSU fields are present.",
            },
            "pairwise_difference_symmetry": {
                "status": "not_assessed",
                "reason": "Wilcoxon signed-rank post-hoc interpretation assumes symmetric paired differences.",
            },
        },
        "inference_scope": "exploratory_geography_level_only",
        "limitations": [
            "The analysis uses aggregate AISHE geography-level records, not individual-level outcomes.",
            "The statewide/UT universe is not a probability sample; p-values do not establish national population significance.",
            "No survey design adjustment is possible.",
        ],
    }

    if len(complete) < 2:
        response["interpretation"] = "At least two complete geography blocks are required."
        return response

    if np.allclose(
        complete.to_numpy(dtype=float),
        complete.iloc[:, [0]].to_numpy(dtype=float),
        rtol=0.0,
        atol=1e-12,
    ):
        pairwise = [
            {
                "first_group": str(first_group),
                "second_group": str(second_group),
                "sample_size": int(len(complete)),
                "zero_difference_count": int(len(complete)),
                "test_statistic": 0.0,
                "median_difference": 0.0,
                "p_value_raw": 1.0,
                "p_value_adjusted": 1.0,
                "confidence_interval": median_confidence_interval(
                    pd.Series(np.zeros(len(complete))),
                    confidence=1 - alpha,
                ),
                "confidence_interval_scope": (
                    "Unadjusted exact interval for the median paired difference; "
                    "not survey-design adjusted."
                ),
                "rank_biserial": 0.0,
                "status": "all_paired_differences_zero",
                "model_decision": "fail_to_reject_null_after_holm",
            }
            for first_group, second_group in combinations(groups, 2)
        ]
        response.update(
            {
                "test_statistic": 0.0,
                "p_value_raw": 1.0,
                "kendalls_w": 0.0,
                "pairwise_results": pairwise,
                "multiple_testing": {
                    "method": "Holm-Bonferroni",
                    "family_size": len(pairwise),
                    "alpha": alpha,
                    "adjustment_applied_to": (
                        "All available planned pairwise contrasts for this selected family."
                    ),
                },
                "model_decision": "fail_to_reject_null_under_friedman_model",
                "interpretation": "All repeated values are identical within every geography block.",
            }
        )
        return response

    friedman = stats.friedmanchisquare(
        *(complete[group].to_numpy(dtype=float) for group in groups)
    )
    if not np.isfinite(friedman.statistic) or not np.isfinite(friedman.pvalue):
        response["interpretation"] = (
            "The Friedman test statistic is not estimable from these tied blocks."
        )
        return response
    omnibus_p = float(friedman.pvalue)
    response.update(
        {
            "test_statistic": float(friedman.statistic),
            "p_value_raw": omnibus_p,
            "kendalls_w": float(friedman.statistic / (len(complete) * (len(groups) - 1))),
            "model_decision": (
                "reject_null_under_friedman_model"
                if omnibus_p < alpha
                else "fail_to_reject_null_under_friedman_model"
            ),
        }
    )

    pairwise: list[dict[str, object]] = []
    for first_group, second_group in combinations(groups, 2):
        pair = numeric[[first_group, second_group]].dropna()
        differences = pair[first_group] - pair[second_group]
        nonzero = differences[differences != 0]
        if len(pair) < 2:
            median_interval = median_confidence_interval(
                differences,
                confidence=1 - alpha,
            )
            pairwise.append(
                {
                    "first_group": str(first_group),
                    "second_group": str(second_group),
                    "sample_size": int(len(pair)),
                    "zero_difference_count": int((differences == 0).sum()),
                    "test_statistic": None,
                    "median_difference": None,
                    "p_value_raw": None,
                    "p_value_adjusted": None,
                    "confidence_interval": median_interval,
                    "confidence_interval_scope": (
                        "Unadjusted exact interval for the median paired difference; "
                        "not survey-design adjusted."
                    ),
                    "rank_biserial": None,
                    "status": "insufficient_matched_pairs",
                }
            )
            continue
        if nonzero.empty:
            statistic = 0.0
            p_value = 1.0
            rank_biserial = 0.0
            status = "all_paired_differences_zero"
        else:
            wilcoxon = stats.wilcoxon(
                pair[first_group],
                pair[second_group],
                zero_method="pratt",
                alternative="two-sided",
                method="auto",
            )
            statistic = float(wilcoxon.statistic)
            p_value = float(wilcoxon.pvalue)
            ranks = stats.rankdata(np.abs(nonzero.to_numpy(dtype=float)))
            positive_ranks = float(ranks[nonzero.to_numpy(dtype=float) > 0].sum())
            negative_ranks = float(ranks[nonzero.to_numpy(dtype=float) < 0].sum())
            rank_biserial = (positive_ranks - negative_ranks) / float(ranks.sum())
            status = "tested"
        median_interval = median_confidence_interval(
            differences,
            confidence=1 - alpha,
        )
        pairwise.append(
            {
                "first_group": str(first_group),
                "second_group": str(second_group),
                "sample_size": int(len(pair)),
                "zero_difference_count": int((differences == 0).sum()),
                "test_statistic": statistic,
                "median_difference": float(differences.median()),
                "p_value_raw": p_value,
                "p_value_adjusted": None,
                "confidence_interval": median_interval,
                "confidence_interval_scope": (
                    "Unadjusted exact interval for the median paired difference; "
                    "not survey-design adjusted."
                ),
                "rank_biserial": float(rank_biserial),
                "status": status,
            }
        )

    tested = [
        index
        for index, result in enumerate(pairwise)
        if result["p_value_raw"] is not None
    ]
    adjusted = holm_adjust(
        [float(pairwise[index]["p_value_raw"]) for index in tested],
        alpha=alpha,
    )
    for index, adjustment in zip(tested, adjusted):
        pairwise[index]["p_value_adjusted"] = adjustment["p_value_adjusted"]
        pairwise[index]["model_decision"] = (
            "reject_null_after_holm"
            if adjustment["reject_null"]
            else "fail_to_reject_null_after_holm"
        )

    response["pairwise_results"] = pairwise
    response["multiple_testing"] = {
        "method": "Holm-Bonferroni",
        "family_size": len(tested),
        "alpha": alpha,
        "adjustment_applied_to": "All available planned pairwise contrasts for this selected family.",
    }
    response["interpretation"] = (
        "The omnibus and Holm-adjusted pairwise results are exploratory model-based "
        "comparisons of matched geography aggregates, not population-level inference."
    )
    return response


def supported_hypothesis_catalogue() -> list[dict[str, object]]:
    unavailable_reason = (
        "Published PLFS state/UT aggregate estimates are available, but unit-level "
        "microdata and survey-design fields are not loaded. Descriptive group "
        "comparisons are available, but workforce hypothesis tests and "
        "design-adjusted uncertainty cannot be justified from these aggregates."
    )
    return [
        {
            "id": "ger_gender_difference",
            "label": "Gender-specific GER difference",
            "available": True,
            "research_question": "Do female and male GER values differ across matched state/UT geographies?",
            "null_hypothesis": "The mean paired Female-minus-Male GER difference is zero.",
            "alternative_hypothesis": "The mean paired Female-minus-Male GER difference is not zero.",
            "variables": ["GER (%)", "gender", "geography"],
            "dataset": "AISHE",
            "reference_period": "Selected report edition and academic year.",
            "test": "Paired two-sided t-test; Shapiro-Wilk diagnostic on paired differences.",
            "run_endpoint": "/api/v1/statistics/education/comparison",
            "population": "Observed geographic aggregates in one AISHE report edition and academic year.",
            "assumptions": (
                "Matched geography pairs; approximately normal paired differences for the t model; "
                "independence between geographies is unverified."
            ),
            "limitations": "Exploratory only; no survey weights, strata, PSU, or probability sample.",
        },
        {
            "id": "ger_category_differences",
            "label": "GER differences across AISHE categories",
            "available": True,
            "research_question": "Do reported GER distributions differ across All, Scheduled Caste, and Scheduled Tribe categories?",
            "null_hypothesis": "The GER distributions are the same across the three matched categories.",
            "alternative_hypothesis": "At least one category differs.",
            "variables": ["GER (%)", "AISHE category", "geography"],
            "dataset": "AISHE",
            "reference_period": "Selected report edition and academic year.",
            "test": "Friedman repeated-measures omnibus; Wilcoxon signed-rank pairwise tests with Holm correction.",
            "run_endpoint": "/api/v1/hypothesis-tests/education/categories",
            "population": "Matched geography aggregates for one report edition and academic year; gender group Both.",
            "assumptions": (
                "Complete repeated geography blocks; independent geographies; symmetric paired "
                "differences for Wilcoxon interpretation. These assumptions are not all verified."
            ),
            "limitations": "Categories overlap conceptually; inference is exploratory and not workforce-related.",
        },
        {
            "id": "ger_academic_period_differences",
            "label": "GER differences across academic years",
            "available": True,
            "research_question": "Do GER distributions change across comparable academic years in one report edition?",
            "null_hypothesis": "The GER distributions are the same across the selected report edition's academic years.",
            "alternative_hypothesis": "At least one academic year differs.",
            "variables": ["GER (%)", "academic year", "geography"],
            "dataset": "AISHE",
            "reference_period": "Comparable academic years within one selected report edition.",
            "test": "Friedman repeated-measures omnibus; Wilcoxon signed-rank pairwise tests with Holm correction.",
            "run_endpoint": "/api/v1/hypothesis-tests/education/periods",
            "population": "Matched geography aggregates within one AISHE report edition and selected category/gender.",
            "assumptions": (
                "Complete repeated geography blocks; independent geographies; symmetric paired "
                "differences for Wilcoxon interpretation. These assumptions are not all verified."
            ),
            "limitations": "Repeated academic years are descriptive aggregate series; no causal or population inference.",
        },
        {
            "id": "workforce_hypotheses",
            "label": "LFPR, WPR, unemployment, rural/urban, age, sector and education-employment hypotheses",
            "available": False,
            "research_question": "Do workforce outcomes differ by state, gender, rural/urban status, age, education or industry?",
            "null_hypothesis": None,
            "alternative_hypothesis": None,
            "variables": ["LFPR", "WPR", "unemployment", "employment"],
            "test": None,
            "run_endpoint": None,
            "population": None,
            "limitations": unavailable_reason,
        },
    ]
