from pathlib import Path

import pandas as pd
import pytest

from app.data_science.survey_inference import (
    taylor_linearized_mean,
    weighted_estimate_summary,
)
from app.ml.forecasting import chronological_forecast_backtest
from app.pipelines.processing.district_geo import (
    normalize_district_name,
    validate_district_observations,
)
from app.pipelines.processing.employer_demand import (
    compute_supply_demand_gap,
    parse_and_normalize_skills,
    validate_employer_demand,
)
from app.pipelines.processing.historical_workforce import (
    detect_methodology_breaks,
    normalize_historical_workforce,
    validate_historical_workforce,
)
from app.pipelines.processing.plfs_microdata import (
    FixedWidthField,
    apply_plfs_multiplier,
    parse_fixed_width_file,
    plfs_microdata_access_status,
    validate_and_join_household_person,
)


def test_historical_workforce_normalization_and_methodology_break() -> None:
    frame = pd.DataFrame(
        [
            {
                "Source ID": "plfs-test",
                "Reference Period": "2024",
                "Geography Name": " Kerala ",
                "Geography Level": "state_or_ut",
                "Age Group": "All Ages",
                "Rural Urban": "Total",
                "Gender": "F",
                "Period": "2024",
                "Unit": "percent",
                "Participation Rate": "40.5",
            },
            {
                "Source ID": "plfs-test",
                "Reference Period": "2025",
                "Geography Name": "Kerala",
                "Geography Level": "state_or_ut",
                "Age Group": "all ages",
                "Rural Urban": "all",
                "Gender": "female",
                "Period": "2025",
                "Unit": "percent",
                "Participation Rate": "41.0",
            },
        ]
    )
    cleaned = normalize_historical_workforce(frame)
    report = validate_historical_workforce(cleaned)

    assert cleaned["gender"].tolist() == ["female", "female"]
    assert cleaned["rural_urban"].tolist() == ["all", "all"]
    assert report.status == "Warning"
    assert len(report.methodology_warnings) == 1
    assert detect_methodology_breaks(["2023", "2024"]) == []


def test_forecasting_backtest_includes_ses_and_arima_when_sufficient_history() -> None:
    frame = pd.DataFrame(
        {
            "period": [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
            "lfpr": [40.0, 41.2, 42.1, 43.0, 44.3, 45.1, 46.2, 47.0],
        }
    )
    result = chronological_forecast_backtest(
        frame,
        period_column="period",
        value_column="lfpr",
    )

    assert result["train_size"] == 6
    assert result["holdout_size"] == 2
    assert "exponential_smoothing" in result
    assert "arima" in result


def test_plfs_microdata_parser_multiplier_and_join(tmp_path: Path) -> None:
    fwf_path = tmp_path / "sample.txt"
    fwf_path.write_text("001010500\n001021000\n", encoding="utf-8")
    layout = [
        FixedWidthField("fsu", 1, 3),
        FixedWidthField("ssu", 4, 2),
        FixedWidthField("mult", 6, 4, dtype="float"),
    ]
    households = parse_fixed_width_file(fwf_path, layout)
    households = apply_plfs_multiplier(households)
    persons = pd.DataFrame(
        [
            {"fsu": "001", "ssu": "01", "person_id": "1"},
            {"fsu": "001", "ssu": "01", "person_id": "2"},
            {"fsu": "001", "ssu": "02", "person_id": "1"},
        ]
    )
    joined, report = validate_and_join_household_person(households, persons)

    assert households["final_weight"].tolist() == [5.0, 10.0]
    assert report["joined_rows"] == 3
    assert report["unmatched_person_rows"] == 0
    assert plfs_microdata_access_status()["status"] == "BLOCKED"
    assert len(joined) == 3


def test_survey_inference_weighted_and_taylor_linearized() -> None:
    weighted = weighted_estimate_summary(
        pd.Series([1.0, 0.0, 1.0]),
        pd.Series([2.0, 1.0, 1.0]),
        is_proportion=True,
    )
    assert weighted["weighted_proportion"] == pytest.approx(0.75)
    assert weighted["weighted_total"] == pytest.approx(3.0)

    df = pd.DataFrame(
        {
            "value": [10.0, 12.0, 20.0, 22.0, 15.0, 17.0, 25.0, 27.0],
            "weight": [1.0, 2.0, 1.5, 1.0, 2.0, 1.5, 1.0, 2.0],
            "stratum": ["S1", "S1", "S1", "S1", "S2", "S2", "S2", "S2"],
            "psu": ["P1", "P1", "P2", "P2", "P3", "P3", "P4", "P4"],
        }
    )
    result = taylor_linearized_mean(
        df,
        value_column="value",
        weight_column="weight",
        stratum_column="stratum",
        psu_column="psu",
    )
    assert result["estimate_type"] == "survey_design_taylor_linearized"
    assert result["degrees_of_freedom"] == 2
    assert result["confidence_low"] < result["weighted_mean"] < result["confidence_high"]


def test_employer_demand_skills_and_gap_framework() -> None:
    assert parse_and_normalize_skills("Py, SQL Server; MS Excel, powerbi") == [
        "excel",
        "power bi",
        "python",
        "sql",
    ]
    demand = pd.DataFrame(
        [
            {
                "source_id": "test",
                "period": "2025",
                "geography_name": "Kerala",
                "occupation_code": "2512",
                "occupation_title": "Software Developer",
                "vacancy_count": 100,
            }
        ]
    )
    supply = pd.DataFrame(
        [
            {
                "geography_name": "Kerala",
                "period": "2025",
                "occupation_code": "2512",
                "qualified_supply_count": 80,
            }
        ]
    )
    assert validate_employer_demand(demand)["status"] == "Passed"
    gaps = compute_supply_demand_gap(supply, demand)
    assert gaps[0]["gap_supply_minus_demand"] == -20.0
    assert gaps[0]["status"] == "shortage"


def test_district_geo_normalization_and_validation() -> None:
    codebook = {normalize_district_name("Ernakulam"): ("588", "Ernakulam")}
    frame = pd.DataFrame(
        [
            {"district_name": "Ernakulam", "boundary_year": 2021},
            {"district_name": "Unknown District", "boundary_year": 2021},
        ]
    )
    report = validate_district_observations(frame, codebook)

    assert report["status"] == "Warning"
    assert report["matched_districts"] == 1
    assert report["unmatched_districts"] == ["Unknown District"]
    assert report["match_coverage_percent"] == 50.0
    assert report["boundary_years"] == [2021]

    aliased = validate_district_observations(
        pd.DataFrame([{"district_name": "Cochin", "boundary_year": 2021}]),
        codebook,
        aliases={"Cochin": "Ernakulam"},
    )
    assert aliased["status"] == "Passed"
    assert aliased["match_coverage_percent"] == 100.0


def test_edge_cases_for_hardened_modules(tmp_path: Path) -> None:
    # 1. Historical workforce rejects non-finite values
    bad_hist = pd.DataFrame(
        [
            {
                "source_id": "plfs-test",
                "reference_period": "2025",
                "geography_name": "Kerala",
                "geography_level": "state_or_ut",
                "age_group": "all ages",
                "rural_urban": "all",
                "gender": "person",
                "period": "2025",
                "unit": "percent",
                "participation_rate": float("inf"),
            }
        ]
    )
    hist_report = validate_historical_workforce(bad_hist)
    assert hist_report.status == "Failed"
    assert any(issue["code"] == "RATE_NON_FINITE" for issue in hist_report.issues)

    # 2. Forecasting rejects duplicate periods and non-finite values
    with pytest.raises(ValueError, match="Duplicate periods"):
        chronological_forecast_backtest(
            pd.DataFrame({"period": [2021, 2021, 2022, 2023], "v": [1.0, 2.0, 3.0, 4.0]}),
            period_column="period",
            value_column="v",
        )
    with pytest.raises(ValueError, match="finite"):
        chronological_forecast_backtest(
            pd.DataFrame({"period": [2021, 2022, 2023, 2024], "v": [1.0, float("inf"), 3.0, 4.0]}),
            period_column="period",
            value_column="v",
        )

    # 3. PLFS microdata rejects overlapping layouts and truncated lines
    sample = tmp_path / "short.txt"
    sample.write_text("001\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Overlapping"):
        parse_fixed_width_file(
            sample,
            [FixedWidthField("a", 1, 3), FixedWidthField("b", 3, 2)],
        )
    with pytest.raises(ValueError, match="Truncated record at line 1"):
        parse_fixed_width_file(
            sample,
            [FixedWidthField("a", 1, 3), FixedWidthField("b", 4, 2)],
            strict_length=True,
        )

    # 4. Survey inference reports excluded reasons transparently
    df_surv = pd.DataFrame(
        {
            "value": [10.0, 12.0, 20.0, 22.0, float("nan")],
            "weight": [1.0, 2.0, 1.5, 1.0, 1.0],
            "stratum": ["S1", "S1", "S1", "S1", "S1"],
            "psu": ["P1", "P1", "P2", "P2", "P2"],
        }
    )
    surv_res = taylor_linearized_mean(
        df_surv,
        value_column="value",
        weight_column="weight",
        stratum_column="stratum",
        psu_column="psu",
    )
    assert surv_res["n_excluded"] == 1
    assert surv_res["excluded_reasons"]["missing_or_non_finite_value"] == 1

    # 5. Employer demand rejects non-finite vacancy counts
    bad_demand = pd.DataFrame(
        [
            {
                "source_id": "test",
                "period": "2025",
                "geography_name": "Kerala",
                "occupation_code": "2512",
                "occupation_title": "Software Developer",
                "vacancy_count": float("inf"),
            }
        ]
    )
    assert validate_employer_demand(bad_demand)["status"] == "Failed"
