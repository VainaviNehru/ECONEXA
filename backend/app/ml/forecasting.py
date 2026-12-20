import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error


def chronological_forecast_backtest(
    frame: pd.DataFrame,
    *,
    period_column: str,
    value_column: str,
) -> dict[str, object]:
    if period_column not in frame.columns or value_column not in frame.columns:
        raise ValueError("Period or value column not found")

    data = frame[[period_column, value_column]].dropna().sort_values(period_column)
    values = pd.to_numeric(data[value_column], errors="coerce").dropna().to_numpy(dtype=float)
    if len(values) < 4:
        raise ValueError("At least four observations are required")

    split = max(2, len(values) - 2)
    train, test = values[:split], values[split:]
    x_train = np.arange(split).reshape(-1, 1)
    x_test = np.arange(split, len(values)).reshape(-1, 1)

    naive = np.repeat(train[-1], len(test))
    naive_mae = float(mean_absolute_error(test, naive))
    naive_rmse = float(mean_squared_error(test, naive) ** 0.5)

    model = LinearRegression().fit(x_train, train)
    predicted = model.predict(x_test)
    linear_mae = float(mean_absolute_error(test, predicted))
    linear_rmse = float(mean_squared_error(test, predicted) ** 0.5)

    return {
        "validation": "chronological holdout",
        "holdout_size": len(test),
        "baseline": {
            "model": "naive-last-value",
            "mae": naive_mae,
            "rmse": naive_rmse,
        },
        "linear_trend": {
            "model": "linear-regression-on-time",
            "mae": linear_mae,
            "rmse": linear_rmse,
            "coefficient": float(model.coef_[0]),
            "intercept": float(model.intercept_),
        },
    }
