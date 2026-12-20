import numpy as np
import pandas as pd
from scipy import stats


def time_series_summary(
    frame: pd.DataFrame,
    *,
    period_column: str,
    value_column: str,
    moving_average_window: int = 3,
) -> pd.DataFrame:
    if period_column not in frame.columns or value_column not in frame.columns:
        raise ValueError("Period or value column not found")
    if moving_average_window < 2:
        raise ValueError("moving_average_window must be at least 2")

    result = frame[[period_column, value_column]].copy()
    result[value_column] = pd.to_numeric(result[value_column], errors="coerce")
    result = result.sort_values(period_column).reset_index(drop=True)
    result["period_change"] = result[value_column].diff()
    result["percent_change"] = result[value_column].pct_change() * 100
    result["moving_average"] = (
        result[value_column].rolling(window=moving_average_window, min_periods=1).mean()
    )
    return result


def linear_trend(
    frame: pd.DataFrame,
    *,
    period_column: str,
    value_column: str,
) -> dict[str, float | str]:
    if period_column not in frame.columns or value_column not in frame.columns:
        raise ValueError("Period or value column not found")

    result = frame[[period_column, value_column]].dropna().copy()
    if len(result) < 3:
        raise ValueError("At least three observations are required")

    numeric_period = pd.to_numeric(result[period_column], errors="coerce")
    if numeric_period.isna().all():
        numeric_period = pd.to_datetime(result[period_column], errors="coerce").map(
            lambda value: value.value if not pd.isna(value) else np.nan
        )
    if numeric_period.isna().sum():
        raise ValueError("Period values must be numeric or recognizable dates")

    values = pd.to_numeric(result[value_column], errors="coerce")
    if values.isna().sum():
        raise ValueError("Value column must be numeric")

    trend = stats.linregress(numeric_period.to_numpy(dtype=float), values.to_numpy(dtype=float))
    return {
        "method": "ordinary least-squares linear trend",
        "slope": float(trend.slope),
        "intercept": float(trend.intercept),
        "r_squared": float(trend.rvalue**2),
        "p_value": float(trend.pvalue),
        "standard_error": float(trend.stderr),
    }


def kendall_trend(
    frame: pd.DataFrame,
    *,
    period_column: str,
    value_column: str,
) -> dict[str, float | str]:
    if period_column not in frame.columns or value_column not in frame.columns:
        raise ValueError("Period or value column not found")

    result = frame[[period_column, value_column]].dropna().copy()
    if len(result) < 3:
        raise ValueError("At least three observations are required")

    result = result.sort_values(period_column)
    values = pd.to_numeric(result[value_column], errors="coerce")
    if values.isna().sum():
        raise ValueError("Value column must be numeric")

    trend = stats.kendalltau(
        np.arange(len(values)),
        values.to_numpy(dtype=float),
    )
    return {
        "method": "Kendall rank trend association",
        "tau": float(trend.statistic),
        "p_value": float(trend.pvalue),
    }
