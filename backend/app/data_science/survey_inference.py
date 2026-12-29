import numpy as np
import pandas as pd
from scipy import stats


def _validate_weights(values: pd.Series, weights: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    v = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
    w = pd.to_numeric(weights, errors="coerce").to_numpy(dtype=float)
    if v.shape != w.shape:
        raise ValueError("values and weights must have the same length")
    if np.any(np.isfinite(w) & (w < 0)):
        raise ValueError("Survey weights cannot be negative")
    valid = np.isfinite(v) & np.isfinite(w) & (w > 0)
    if not valid.any():
        raise ValueError("At least one finite observation with a positive weight is required")
    return v[valid], w[valid]


def weighted_estimate_summary(
    values: pd.Series,
    weights: pd.Series,
    *,
    is_proportion: bool = False,
) -> dict[str, object]:
    v, w = _validate_weights(values, weights)
    if is_proportion and np.any((v < 0) | (v > 1)):
        raise ValueError("Proportion indicators must be coded in [0, 1]")

    weight_sum = float(np.sum(w))
    weighted_mean = float(np.sum(w * v) / weight_sum)
    weighted_total = float(np.sum(w * v))
    unweighted_mean = float(np.mean(v))
    return {
        "n_valid": int(len(v)),
        "weight_sum": weight_sum,
        "weighted_mean": weighted_mean,
        "weighted_proportion": weighted_mean if is_proportion else None,
        "weighted_total": weighted_total,
        "unweighted_mean": unweighted_mean,
        "estimate_type": "weighted_only_no_design_variance",
    }


def taylor_linearized_mean(
    frame: pd.DataFrame,
    *,
    value_column: str,
    weight_column: str,
    stratum_column: str,
    psu_column: str,
    confidence: float = 0.95,
) -> dict[str, object]:
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    for column in (value_column, weight_column, stratum_column, psu_column):
        if column not in frame.columns:
            raise ValueError(f"Required survey-design column not found: {column}")

    data = frame[[value_column, weight_column, stratum_column, psu_column]].copy()
    data[value_column] = pd.to_numeric(data[value_column], errors="coerce")
    data[weight_column] = pd.to_numeric(data[weight_column], errors="coerce")
    if (data[weight_column] < 0).any():
        raise ValueError("Survey weights cannot be negative")
    val_arr = data[value_column].to_numpy(dtype=float, na_value=np.nan)
    wt_arr = data[weight_column].to_numpy(dtype=float, na_value=np.nan)
    val_ok = np.isfinite(val_arr)
    wt_ok = np.isfinite(wt_arr) & (wt_arr > 0)
    design_ok = (data[stratum_column].notna() & data[psu_column].notna()).to_numpy()
    valid = val_ok & wt_ok & design_ok
    excluded_reasons = {
        "missing_or_non_finite_value": int((~val_ok).sum()),
        "missing_or_non_positive_weight": int((~wt_ok).sum()),
        "missing_design_id": int((~design_ok).sum()),
    }
    clean = data.loc[valid].copy()
    if len(clean) < 2:
        raise ValueError("At least two valid observations with design fields are required")

    y = clean[value_column].to_numpy(dtype=float)
    w = clean[weight_column].to_numpy(dtype=float)
    w_sum = float(np.sum(w))
    y_bar = float(np.sum(w * y) / w_sum)
    unweighted_mean = float(np.mean(y))
    clean["_z"] = w * (y - y_bar) / w_sum

    psu_totals = (
        clean.groupby([stratum_column, psu_column], observed=True)["_z"]
        .sum()
        .reset_index()
    )
    variance = 0.0
    total_psus = 0
    strata_count = 0
    lonely_strata = 0
    for _stratum, group in psu_totals.groupby(stratum_column, observed=True):
        m_h = len(group)
        strata_count += 1
        total_psus += m_h
        if m_h < 2:
            lonely_strata += 1
            continue
        z_h = group["_z"].to_numpy(dtype=float)
        z_bar_h = float(np.mean(z_h))
        variance += (m_h / (m_h - 1)) * float(np.sum((z_h - z_bar_h) ** 2))

    df = total_psus - strata_count
    if df < 1:
        raise ValueError("At least two PSUs in one stratum are required for variance estimation")

    se = float(np.sqrt(max(0.0, variance)))
    t_crit = float(stats.t.ppf((1 + confidence) / 2, df))
    return {
        "estimate_type": "survey_design_taylor_linearized",
        "n_valid": int(len(clean)),
        "n_excluded": int(len(data) - len(clean)),
        "excluded_reasons": excluded_reasons,
        "strata_count": int(strata_count),
        "psu_count": int(total_psus),
        "lonely_strata": int(lonely_strata),
        "degrees_of_freedom": int(df),
        "weighted_mean": y_bar,
        "unweighted_mean": unweighted_mean,
        "standard_error": se,
        "confidence_level": confidence,
        "confidence_low": y_bar - t_crit * se,
        "confidence_high": y_bar + t_crit * se,
        "limitations": (
            [
                f"{lonely_strata} stratum/strata had a single PSU and contributed zero to variance."
            ]
            if lonely_strata
            else []
        ),
    }
