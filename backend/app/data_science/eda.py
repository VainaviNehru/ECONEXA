import pandas as pd


def descriptive_summary(frame: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    summary: dict[str, dict[str, float | int]] = {}
    numeric = frame.select_dtypes(include="number")

    for column in numeric.columns:
        series = numeric[column].dropna()
        summary[str(column)] = {
            "count": int(series.count()),
            "missing": int(frame[column].isna().sum()),
            "mean": float(series.mean()) if len(series) else 0.0,
            "median": float(series.median()) if len(series) else 0.0,
            "std": float(series.std(ddof=1)) if len(series) > 1 else 0.0,
            "min": float(series.min()) if len(series) else 0.0,
            "q25": float(series.quantile(0.25)) if len(series) else 0.0,
            "q75": float(series.quantile(0.75)) if len(series) else 0.0,
            "max": float(series.max()) if len(series) else 0.0,
        }
    return summary
