import numpy as np
import pandas as pd


def education_indicator_summary(
    frame: pd.DataFrame,
    *,
    indicator: str,
) -> dict[str, object]:
    if indicator not in {"ger", "gpi"}:
        raise ValueError("indicator must be 'ger' or 'gpi'")
    if indicator not in frame.columns:
        raise ValueError(f"Indicator column not found: {indicator}")

    raw_values = pd.to_numeric(frame[indicator], errors="coerce")
    finite_mask = np.isfinite(raw_values.to_numpy(dtype=float, na_value=np.nan))
    values = raw_values.iloc[np.flatnonzero(finite_mask)]
    if len(values) == 0:
        return {
            "count": 0,
            "missing": int(raw_values.isna().sum()),
            "mean": None,
            "median": None,
            "mode": None,
            "std": None,
            "variance": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "min": None,
            "max": None,
            "skewness": None,
            "kurtosis": None,
        }

    q1 = float(values.quantile(0.25))
    q3 = float(values.quantile(0.75))
    mode_values = values.mode()
    skewness = float(values.skew()) if len(values) > 2 else None
    kurtosis = float(values.kurt()) if len(values) > 3 else None
    return {
        "count": int(values.count()),
        "missing": int(raw_values.isna().sum()),
        "mean": float(values.mean()),
        "median": float(values.median()),
        "mode": (
            float(mode_values.iloc[0])
            if len(mode_values) and int(values.value_counts().max()) > 1
            else None
        ),
        "std": float(values.std(ddof=1)) if len(values) > 1 else None,
        "variance": float(values.var(ddof=1)) if len(values) > 1 else None,
        "q1": q1,
        "q3": q3,
        "iqr": float(q3 - q1),
        "min": float(values.min()),
        "max": float(values.max()),
        "skewness": skewness if skewness is not None and np.isfinite(skewness) else None,
        "kurtosis": kurtosis if kurtosis is not None and np.isfinite(kurtosis) else None,
    }


def education_distribution(
    frame: pd.DataFrame,
    *,
    indicator: str,
    group_column: str,
) -> list[dict]:
    if indicator not in frame.columns:
        raise ValueError(f"Indicator column not found: {indicator}")
    if group_column not in frame.columns:
        raise ValueError(f"Grouping column not found: {group_column}")

    clean = frame[[group_column, indicator]].copy()
    clean[indicator] = pd.to_numeric(clean[indicator], errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    )
    grouped = clean.groupby(group_column, dropna=True)[indicator]
    return [
        {
            "group": str(group),
            "count": int(values.count()),
            "mean": float(values.mean()) if values.count() else None,
            "median": float(values.median()) if values.count() else None,
            "std": float(values.std(ddof=1)) if values.count() > 1 else 0.0,
        }
        for group, values in grouped
    ]


def education_time_series(
    frame: pd.DataFrame,
    *,
    indicator: str,
) -> list[dict]:
    if indicator not in frame.columns:
        raise ValueError(f"Indicator column not found: {indicator}")
    if "academic_year" not in frame.columns:
        raise ValueError("academic_year column not found")

    clean = frame[["academic_year", indicator, "category"]].copy()
    clean[indicator] = pd.to_numeric(clean[indicator], errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    )
    grouped = clean.groupby(
        ["academic_year", "category"],
        dropna=True,
        sort=True,
    )[indicator]

    return [
        {
            "academic_year": str(year),
            "category": str(category),
            "count": int(values.count()),
            "mean": float(values.mean()) if values.count() else None,
        }
        for (year, category), values in grouped
    ]


def education_outlier_summary(
    frame: pd.DataFrame,
    *,
    indicator: str,
) -> dict[str, object]:
    if indicator not in frame.columns:
        raise ValueError(f"Indicator column not found: {indicator}")

    values = pd.to_numeric(frame[indicator], errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    ).dropna()
    if len(values) < 4:
        return {
            "method": "IQR",
            "q1": None,
            "q3": None,
            "iqr": None,
            "lower_bound": None,
            "upper_bound": None,
            "outlier_count": 0,
        }

    q1 = float(values.quantile(0.25))
    q3 = float(values.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = values[(values < lower) | (values > upper)]
    return {
        "method": "IQR",
        "q1": q1,
        "q3": q3,
        "iqr": float(iqr),
        "lower_bound": float(lower),
        "upper_bound": float(upper),
        "outlier_count": int(outliers.count()),
        "outliers": [
            float(value) for value in outliers.sort_values().unique()
        ],
    }
