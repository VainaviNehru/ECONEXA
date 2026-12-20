import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split


def compare_employment_regression(
    frame: pd.DataFrame,
    *,
    target_column: str,
    predictor_columns: list[str],
    ridge_alpha: float = 1.0,
) -> dict[str, object]:
    required = [target_column, *predictor_columns]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"Required columns not found: {missing}")

    data = frame[required].dropna()
    if len(data) < 8:
        raise ValueError("At least eight complete observations are required")

    x = data[predictor_columns]
    y = data[target_column]
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.25,
        random_state=42,
    )

    results: dict[str, object] = {}
    for name, model in (
        ("linear", LinearRegression()),
        ("ridge", Ridge(alpha=ridge_alpha)),
    ):
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        results[name] = {
            "r2": float(r2_score(y_test, predicted)),
            "mae": float(mean_absolute_error(y_test, predicted)),
            "rmse": float(mean_squared_error(y_test, predicted) ** 0.5),
            "coefficients": {
                column: float(coefficient)
                for column, coefficient in zip(predictor_columns, model.coef_)
            },
        }
    return results
