import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import SimpleExpSmoothing


def _safe_mape(actual: np.ndarray, predicted: np.ndarray) -> float | None:
    if np.any(actual == 0):
        return None
    return float(np.mean(np.abs((actual - predicted) / actual)) * 100.0)


def chronological_forecast_backtest(
    frame: pd.DataFrame,
    *,
    period_column: str,
    value_column: str,
) -> dict[str, object]:
    if period_column not in frame.columns or value_column not in frame.columns:
        raise ValueError("Period or value column not found")

    data = frame[[period_column, value_column]].dropna().sort_values(period_column)
    if data[period_column].duplicated().any():
        raise ValueError("Duplicate periods detected; aggregate or deduplicate before forecasting")
    raw_values = pd.to_numeric(data[value_column], errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(raw_values).all():
        raise ValueError("Forecast values must be finite numbers without NaN or infinity")
    values = raw_values
    if len(values) < 4:
        raise ValueError("At least four observations are required")

    split = max(2, len(values) - 2)
    train, test = values[:split], values[split:]
    x_train = np.arange(split).reshape(-1, 1)
    x_test = np.arange(split, len(values)).reshape(-1, 1)

    naive = np.repeat(train[-1], len(test))
    naive_mae = float(mean_absolute_error(test, naive))
    naive_rmse = float(mean_squared_error(test, naive) ** 0.5)
    naive_mape = _safe_mape(test, naive)

    model = LinearRegression().fit(x_train, train)
    predicted = model.predict(x_test)
    linear_mae = float(mean_absolute_error(test, predicted))
    linear_rmse = float(mean_squared_error(test, predicted) ** 0.5)
    linear_mape = _safe_mape(test, predicted)

    result: dict[str, object] = {
        "validation": "chronological holdout",
        "holdout_size": len(test),
        "train_size": len(train),
        "baseline": {
            "model": "naive-last-value",
            "mae": naive_mae,
            "rmse": naive_rmse,
            "mape": naive_mape,
        },
        "linear_trend": {
            "model": "linear-regression-on-time",
            "mae": linear_mae,
            "rmse": linear_rmse,
            "mape": linear_mape,
            "coefficient": float(model.coef_[0]),
            "intercept": float(model.intercept_),
        },
    }

    if len(train) >= 4:
        try:
            ses_fit = SimpleExpSmoothing(train, initialization_method="estimated").fit()
            ses_pred = np.asarray(ses_fit.forecast(len(test)), dtype=float)
            result["exponential_smoothing"] = {
                "model": "simple-exponential-smoothing",
                "mae": float(mean_absolute_error(test, ses_pred)),
                "rmse": float(mean_squared_error(test, ses_pred) ** 0.5),
                "mape": _safe_mape(test, ses_pred),
            }
        except Exception as exc:
            result["exponential_smoothing"] = {
                "model": "simple-exponential-smoothing",
                "available": False,
                "reason": str(exc),
            }

        try:
            arima_fit = ARIMA(train, order=(1, 1, 0)).fit()
            arima_forecast = arima_fit.get_forecast(steps=len(test))
            arima_pred = np.asarray(arima_forecast.predicted_mean, dtype=float)
            ci = arima_forecast.conf_int()
            result["arima"] = {
                "model": "arima(1,1,0)",
                "mae": float(mean_absolute_error(test, arima_pred)),
                "rmse": float(mean_squared_error(test, arima_pred) ** 0.5),
                "mape": _safe_mape(test, arima_pred),
                "confidence_intervals": [
                    {"lower": float(row[0]), "upper": float(row[1])} for row in ci
                ],
            }
        except Exception as exc:
            result["arima"] = {
                "model": "arima(1,1,0)",
                "available": False,
                "reason": str(exc),
            }

    return result
