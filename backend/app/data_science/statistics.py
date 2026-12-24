from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


@dataclass(frozen=True)
class TestResult:
    method: str
    statistic: float
    p_value: float | None = None
    degrees_of_freedom: float | None = None
    confidence_low: float | None = None
    confidence_high: float | None = None
    standard_error: float | None = None
    sample_size: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def descriptive_statistics(values: pd.Series) -> dict[str, object]:
    numeric = pd.to_numeric(values, errors="coerce")
    finite_mask = np.isfinite(numeric.to_numpy(dtype=float, na_value=np.nan))
    clean = numeric.iloc[np.flatnonzero(finite_mask)]
    count = int(clean.count())
    missing = int(numeric.isna().sum())
    non_finite = int((numeric.notna() & ~np.isfinite(numeric)).sum())
    if count == 0:
        return {
            "count": 0,
            "missing": missing,
            "non_finite": non_finite,
            "mean": None,
            "median": None,
            "mode": None,
            "variance": None,
            "standard_deviation": None,
            "range": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "coefficient_of_variation": None,
            "percentiles": {},
            "skewness": None,
            "kurtosis": None,
        }

    mode_values = clean.mode()
    mode = (
        float(mode_values.iloc[0])
        if len(mode_values) and int(clean.value_counts().max()) > 1
        else None
    )
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    mean = float(clean.mean())
    standard_deviation = float(clean.std(ddof=1)) if count > 1 else None
    skewness = float(clean.skew()) if count > 2 else None
    kurtosis = float(clean.kurt()) if count > 3 else None
    return {
        "count": count,
        "missing": missing,
        "non_finite": non_finite,
        "mean": mean,
        "median": float(clean.median()),
        "mode": mode,
        "variance": float(clean.var(ddof=1)) if count > 1 else None,
        "standard_deviation": standard_deviation,
        "range": float(clean.max() - clean.min()),
        "q1": q1,
        "q3": q3,
        "iqr": float(q3 - q1),
        "coefficient_of_variation": (
            standard_deviation / abs(mean)
            if standard_deviation is not None and mean != 0
            else None
        ),
        "percentiles": {
            str(percentile): float(clean.quantile(percentile / 100))
            for percentile in (5, 10, 25, 50, 75, 90, 95)
        },
        "skewness": skewness if skewness is not None and np.isfinite(skewness) else None,
        "kurtosis": kurtosis if kurtosis is not None and np.isfinite(kurtosis) else None,
    }


def weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    numeric_values = np.asarray(values, dtype=float)
    numeric_weights = np.asarray(weights, dtype=float)
    if numeric_values.shape != numeric_weights.shape:
        raise ValueError("values and weights must have the same length")
    if np.any(np.isfinite(numeric_weights) & (numeric_weights < 0)):
        raise ValueError("weights cannot be negative")
    valid = (
        np.isfinite(numeric_values)
        & np.isfinite(numeric_weights)
        & (numeric_weights > 0)
    )
    if not valid.any():
        raise ValueError("At least one finite value with a positive weight is required")
    return float(np.average(numeric_values[valid], weights=numeric_weights[valid]))


def histogram_summary(
    values: pd.Series,
    *,
    bins: int = 10,
) -> dict[str, object]:
    if not 1 <= bins <= 50:
        raise ValueError("bins must be between 1 and 50")
    numeric = pd.to_numeric(values, errors="coerce")
    clean = numeric[np.isfinite(numeric.to_numpy(dtype=float, na_value=np.nan))]
    if clean.empty:
        return {"count": 0, "bins": []}
    counts, edges = np.histogram(clean.to_numpy(dtype=float), bins=bins)
    return {
        "count": int(len(clean)),
        "bins": [
            {
                "start": float(edges[index]),
                "end": float(edges[index + 1]),
                "count": int(counts[index]),
            }
            for index in range(len(counts))
        ],
    }


def frequency_distribution(values: pd.Series) -> dict[str, object]:
    observed = values.dropna().astype(str)
    counts = observed.value_counts().sort_index()
    total = int(counts.sum())
    return {
        "total": total,
        "missing": int(values.isna().sum()),
        "categories": [
            {
                "value": str(category),
                "count": int(count),
                "percentage": float(count / total * 100) if total else None,
            }
            for category, count in counts.items()
        ],
    }


def correlation_matrix(
    frame: pd.DataFrame,
    *,
    method: Literal["pearson", "spearman"] = "pearson",
) -> dict[str, dict[str, float]]:
    numeric = frame.select_dtypes(include="number")
    if numeric.shape[1] < 2:
        raise ValueError("At least two numeric columns are required")
    correlations = numeric.corr(method=method)
    return {
        str(row): {str(column): float(value) for column, value in values.items()}
        for row, values in correlations.to_dict(orient="index").items()
    }


def welch_t_test(
    first: pd.Series,
    second: pd.Series,
) -> TestResult:
    first_values = first.dropna().to_numpy(dtype=float)
    second_values = second.dropna().to_numpy(dtype=float)
    if len(first_values) < 2 or len(second_values) < 2:
        raise ValueError("Each sample must contain at least two observations")

    result = stats.ttest_ind(first_values, second_values, equal_var=False)
    return TestResult(
        method="Welch two-sample t-test",
        statistic=float(result.statistic),
        p_value=float(result.pvalue),
        degrees_of_freedom=float(result.df),
        sample_size=len(first_values) + len(second_values),
    )


def mean_confidence_interval(
    values: pd.Series,
    *,
    confidence: float = 0.95,
) -> TestResult:
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    numeric = pd.to_numeric(values, errors="coerce")
    clean_series = numeric[np.isfinite(numeric.to_numpy(dtype=float, na_value=np.nan))]
    clean = clean_series.to_numpy(dtype=float)
    if len(clean) < 2:
        raise ValueError("At least two observations are required")

    mean = float(np.mean(clean))
    standard_error = float(stats.sem(clean))
    if standard_error == 0.0:
        confidence_low, confidence_high = mean, mean
    else:
        interval = stats.t.interval(confidence, len(clean) - 1, loc=mean, scale=standard_error)
        confidence_low, confidence_high = float(interval[0]), float(interval[1])
    return TestResult(
        method=f"{confidence:.0%} mean confidence interval",
        statistic=mean,
        degrees_of_freedom=float(len(clean) - 1),
        confidence_low=confidence_low,
        confidence_high=confidence_high,
        standard_error=standard_error,
        sample_size=len(clean),
    )


def median_confidence_interval(
    values: pd.Series,
    *,
    confidence: float = 0.95,
) -> dict[str, object]:
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    numeric = pd.to_numeric(values, errors="coerce").replace([np.inf, -np.inf], np.nan)
    clean = np.sort(numeric.dropna().to_numpy(dtype=float))
    sample_size = len(clean)
    result: dict[str, object] = {
        "method": "exact distribution-free order-statistic interval for the median",
        "confidence_level": confidence,
        "sample_size": sample_size,
        "estimate": float(np.median(clean)) if sample_size else None,
        "lower": None,
        "upper": None,
        "attainable_coverage": None,
    }
    if sample_size < 2:
        return result

    eligible: list[tuple[int, float]] = []
    for rank in range(1, sample_size // 2 + 1):
        coverage = float(1 - 2 * stats.binom.cdf(rank - 1, sample_size, 0.5))
        if coverage + 1e-12 >= confidence:
            eligible.append((rank, coverage))
    if not eligible:
        result["attainable_coverage"] = float(
            1 - 2 * stats.binom.cdf(0, sample_size, 0.5)
        )
        return result

    rank, coverage = eligible[-1]
    result.update(
        {
            "lower": float(clean[rank - 1]),
            "upper": float(clean[sample_size - rank]),
            "attainable_coverage": coverage,
        }
    )
    return result


def paired_mean_difference(
    first: pd.Series,
    second: pd.Series,
    *,
    confidence: float = 0.95,
) -> TestResult:
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    paired = pd.concat(
        [
            pd.to_numeric(first, errors="coerce").rename("first"),
            pd.to_numeric(second, errors="coerce").rename("second"),
        ],
        axis=1,
    ).replace([np.inf, -np.inf], np.nan).dropna()
    if len(paired) < 2:
        raise ValueError("At least two matched pairs are required")

    differences = paired["first"] - paired["second"]
    mean_difference = float(differences.mean())
    standard_error = float(stats.sem(differences))
    degrees_of_freedom = len(differences) - 1
    margin = float(
        stats.t.ppf((1 + confidence) / 2, degrees_of_freedom) * standard_error
    )
    test = stats.ttest_1samp(differences, popmean=0.0)
    return TestResult(
        method=f"Paired t comparison; first minus second ({confidence:.0%} CI)",
        statistic=mean_difference,
        p_value=float(test.pvalue),
        degrees_of_freedom=float(degrees_of_freedom),
        confidence_low=mean_difference - margin,
        confidence_high=mean_difference + margin,
        standard_error=standard_error,
        sample_size=len(differences),
    )


def paired_effect_size(first: pd.Series, second: pd.Series) -> float | None:
    paired = pd.concat(
        [
            pd.to_numeric(first, errors="coerce").rename("first"),
            pd.to_numeric(second, errors="coerce").rename("second"),
        ],
        axis=1,
    ).replace([np.inf, -np.inf], np.nan).dropna()
    if len(paired) < 2:
        return None
    differences = paired["first"] - paired["second"]
    standard_deviation = float(differences.std(ddof=1))
    if standard_deviation == 0:
        return None
    return float(differences.mean() / standard_deviation)


def ols_regression(
    frame: pd.DataFrame,
    *,
    target: str,
    predictors: list[str],
) -> dict[str, object]:
    if target not in frame.columns:
        raise ValueError(f"Target column not found: {target}")
    missing_predictors = [column for column in predictors if column not in frame.columns]
    if missing_predictors:
        raise ValueError(f"Predictor columns not found: {missing_predictors}")

    data = frame[[target, *predictors]].apply(pd.to_numeric, errors="coerce")
    data = data.replace([np.inf, -np.inf], np.nan).dropna()
    if len(data) < len(predictors) + 2:
        raise ValueError("Not enough complete observations for OLS")
    constant_predictors = [
        column for column in predictors if data[column].nunique() < 2
    ]
    if constant_predictors:
        raise ValueError(
            f"Predictors must vary across observations: {constant_predictors}"
        )

    y = data[target].to_numpy(dtype=float)
    x = sm.add_constant(data[predictors].to_numpy(dtype=float), has_constant="add")
    model = sm.OLS(y, x).fit()
    confidence_intervals = model.conf_int()

    names = ["const", *predictors]
    return {
        "r_squared": float(model.rsquared),
        "adjusted_r_squared": float(model.rsquared_adj),
        "observations": int(model.nobs),
        "coefficients": {
            name: {
                "estimate": float(model.params[index]),
                "standard_error": float(model.bse[index]),
                "p_value": float(model.pvalues[index]),
                "confidence_low": float(confidence_intervals[index, 0]),
                "confidence_high": float(confidence_intervals[index, 1]),
            }
            for index, name in enumerate(names)
        },
    }


def paired_education_association(
    frame: pd.DataFrame,
    *,
    confidence: float = 0.95,
) -> dict[str, object]:
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    required = {"ger", "gpi"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Required columns not found: {sorted(missing)}")

    numeric = frame[["ger", "gpi"]].apply(pd.to_numeric, errors="coerce")
    numeric = numeric.replace([np.inf, -np.inf], np.nan).dropna()
    if len(numeric) < 5:
        raise ValueError("At least five matched GER/GPI geographies are required")
    if numeric["ger"].nunique() < 2 or numeric["gpi"].nunique() < 2:
        raise ValueError("GER and GPI must both vary to estimate associations")

    ger = numeric["ger"].to_numpy(dtype=float)
    gpi = numeric["gpi"].to_numpy(dtype=float)
    pearson = stats.pearsonr(gpi, ger)
    spearman = stats.spearmanr(gpi, ger)
    if abs(float(pearson.statistic)) < 1:
        z_value = float(np.arctanh(pearson.statistic))
        margin = float(
            stats.norm.ppf((1 + confidence) / 2) / np.sqrt(len(numeric) - 3)
        )
        pearson_interval = {
            "confidence_level": confidence,
            "method": "Fisher z approximation",
            "lower": float(np.tanh(z_value - margin)),
            "upper": float(np.tanh(z_value + margin)),
        }
    else:
        pearson_interval = None

    design = sm.add_constant(gpi, has_constant="add")
    model = sm.OLS(ger, design).fit()
    coefficient_interval = model.conf_int(alpha=1 - confidence)
    residuals = np.asarray(model.resid, dtype=float)
    if np.var(residuals) > 0:
        residual_normality = stats.shapiro(residuals)
        normality: dict[str, object] = {
            "test": "Shapiro-Wilk",
            "statistic": float(residual_normality.statistic),
            "p_value": float(residual_normality.pvalue),
            "status": (
                "warning"
                if residual_normality.pvalue < 0.05
                else "no_evidence_against_normality_detected"
            ),
        }
    else:
        normality = {
            "test": "Shapiro-Wilk",
            "statistic": None,
            "p_value": None,
            "status": "not_testable_zero_residual_variance",
        }
    if np.var(residuals) > 0:
        bp_statistic, bp_p_value, _, _ = sm.stats.diagnostic.het_breuschpagan(
            residuals,
            design,
        )
        heteroskedasticity: dict[str, object] = {
            "test": "Breusch-Pagan",
            "statistic": float(bp_statistic),
            "p_value": float(bp_p_value),
            "status": "warning" if bp_p_value < 0.05 else "no_evidence_detected",
        }
    else:
        heteroskedasticity = {
            "test": "Breusch-Pagan",
            "statistic": None,
            "p_value": None,
            "status": "not_testable_zero_residual_variance",
        }

    return {
        "sample_size": int(len(numeric)),
        "correlations": {
            "pearson": {
                "coefficient": float(pearson.statistic),
                "p_value": float(pearson.pvalue),
                "confidence_interval": pearson_interval,
            },
            "spearman": {
                "coefficient": float(spearman.statistic),
                "p_value": float(spearman.pvalue),
                "confidence_interval": None,
                "confidence_interval_note": (
                    "No Spearman confidence interval is estimated in this module."
                ),
            },
        },
        "regression": {
            "method": "ordinary least squares; GER outcome, GPI predictor",
            "target": "ger",
            "predictor": "gpi",
            "observations": int(model.nobs),
            "r_squared": float(model.rsquared),
            "adjusted_r_squared": float(model.rsquared_adj),
            "f_statistic": float(model.fvalue) if np.isfinite(model.fvalue) else None,
            "model_p_value": float(model.f_pvalue) if np.isfinite(model.f_pvalue) else None,
            "coefficients": {
                "intercept": {
                    "estimate": float(model.params[0]),
                    "standard_error": float(model.bse[0]),
                    "p_value": float(model.pvalues[0]),
                    "confidence_low": float(coefficient_interval[0, 0]),
                    "confidence_high": float(coefficient_interval[0, 1]),
                },
                "gpi": {
                    "estimate": float(model.params[1]),
                    "standard_error": float(model.bse[1]),
                    "p_value": float(model.pvalues[1]),
                    "confidence_low": float(coefficient_interval[1, 0]),
                    "confidence_high": float(coefficient_interval[1, 1]),
                },
            },
            "diagnostics": {
                    "residual_normality": normality,
                "heteroskedasticity": heteroskedasticity,
                "condition_number": float(model.condition_number),
                "multicollinearity": (
                    "Not applicable: this model has one predictor."
                ),
            },
        },
        "inference_scope": "exploratory_cross_sectional_geography_association",
        "multiple_testing": (
            "Pearson and Spearman are sensitivity estimates for the same association; "
            "their p-values and the OLS coefficient p-value are unadjusted."
        ),
        "limitations": [
            "GER and GPI are AISHE education indicators, not workforce outcomes.",
            "The regression is a one-predictor association and does not support causal interpretation.",
            "Geographic independence is unverified and no survey-design adjustment is available.",
        ],
    }
