import pandas as pd

from app.data_science.regional import regional_workforce_summary


def test_state_workforce_summary() -> None:
    frame = pd.DataFrame({
        "state_code": ["MH", "MH", "DL"],
        "state_name": ["Maharashtra", "Maharashtra", "Delhi"],
        "employed_count": [100, 200, 80],
        "unemployed_count": [10, 20, 5],
        "labour_force_count": [110, 220, 85],
        "participation_rate": [50.0, 52.0, 48.0],
        "unemployment_rate": [9.09, 9.09, 5.88],
    })

    summary = regional_workforce_summary(
        frame,
        geography_column="state_code",
        name_column="state_name",
    )

    mh = next(row for row in summary if row["geography_code"] == "MH")
    assert mh["row_count"] == 2
    assert mh["employed_count"] == 300
    assert mh["labour_force_count"] == 330
