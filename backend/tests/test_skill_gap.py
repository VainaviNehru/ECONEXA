import pandas as pd
import pytest

from app.data_science.skill_gap import (
    build_estimated_supply_proxy,
    validate_measured_gap_record,
)


def test_estimated_proxy_is_explicitly_labeled() -> None:
    frame = pd.DataFrame({
        "state_code": ["MH", "MH"],
        "period": ["2025", "2025"],
        "qualification_count": [300, 100],
        "employment_count": [200, 100],
    })

    records = build_estimated_supply_proxy(
        frame,
        geography_column="state_code",
        period_column="period",
        supply_count_column="qualification_count",
        employment_count_column="employment_count",
    )

    assert records[0]["indicator_type"] == "estimated"
    assert records[0]["indicator_value"] == 400 / 300
    assert "not a measured skill-demand gap" in records[0]["method"]


def test_measured_gap_requires_provenance() -> None:
    with pytest.raises(ValueError):
        validate_measured_gap_record({
            "indicator_type": "measured",
            "indicator_value": 0.2,
        })
