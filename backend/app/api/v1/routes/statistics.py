from typing import Literal

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.data_science.statistics import (
    descriptive_statistics,
    frequency_distribution,
    histogram_summary,
    mean_confidence_interval,
    paired_education_association,
)
from app.data_science.hypothesis_testing import paired_t_hypothesis
from app.db.session import get_db
from app.models.analytics import (
    EducationObservation,
    SkillGapObservation,
    WorkforceObservation,
)
from app.models.ml import ForecastRun
from app.models.source import DatasetIngestion
from app.pipelines.loading.plfs import PLFS_SOURCE_ID


router = APIRouter(prefix="/statistics", tags=["Statistics"])
EducationIndicator = Literal["ger", "gpi"]
GeographyLevel = Literal["state_or_ut", "country"]


def _indicator_column(indicator: EducationIndicator) -> str:
    return "gross_enrolment_ratio" if indicator == "ger" else "gender_parity_index"


async def query_education_frame(
    db: AsyncSession,
    *,
    indicator: EducationIndicator,
    report_edition: str,
    academic_year: str | None,
    category: str | None,
    geography_level: GeographyLevel,
    geography: str | None = None,
    gender: str | None = None,
    include_all_genders: bool = False,
) -> pd.DataFrame:
    statement = select(EducationObservation).where(
        EducationObservation.source_edition == report_edition,
        EducationObservation.geography_level == geography_level,
        getattr(EducationObservation, _indicator_column(indicator)).is_not(None),
    )
    if academic_year is not None:
        statement = statement.where(
            EducationObservation.academic_year == academic_year
        )
    if category is not None:
        statement = statement.where(EducationObservation.discipline == category)
    if geography is not None:
        statement = statement.where(
            (EducationObservation.geography_name == geography)
            | (EducationObservation.state_code == geography)
        )
    if indicator == "ger":
        if gender is not None:
            statement = statement.where(EducationObservation.gender == gender)
        elif not include_all_genders:
            statement = statement.where(EducationObservation.gender == "Both")
    elif gender is not None:
        raise HTTPException(
            status_code=422,
            detail="Gender filtering is available only for GER observations",
        )

    result = await db.execute(statement)
    column = _indicator_column(indicator)
    rows = [
        {
            "geography": row.geography_name or row.state_code,
            "geography_level": row.geography_level,
            "category": row.discipline,
            "gender": row.gender,
            "academic_year": row.academic_year,
            "report_edition": row.source_edition,
            "value": float(getattr(row, column))
            if getattr(row, column) is not None
            else None,
        }
        for row in result.scalars().all()
    ]
    return pd.DataFrame.from_records(
        rows,
        columns=[
            "geography",
            "geography_level",
            "category",
            "gender",
            "academic_year",
            "report_edition",
            "value",
        ],
    )


def _confidence_interval(values: pd.Series, confidence: float) -> dict[str, object]:
    finite = pd.to_numeric(values, errors="coerce")
    finite = finite[
        np.isfinite(finite.to_numpy(dtype=float, na_value=np.nan))
    ]
    if len(finite) < 2:
        return {
            "available": False,
            "sample_size": int(len(finite)),
            "confidence_level": confidence,
            "method": None,
            "estimate": None,
            "standard_error": None,
            "degrees_of_freedom": None,
            "lower": None,
            "upper": None,
        }
    interval = mean_confidence_interval(finite, confidence=confidence)
    return {
        "available": True,
        "sample_size": interval.sample_size,
        "confidence_level": confidence,
        "method": interval.method,
        "estimate": interval.statistic,
        "standard_error": interval.standard_error,
        "degrees_of_freedom": interval.degrees_of_freedom,
        "lower": interval.confidence_low,
        "upper": interval.confidence_high,
        "population_inference_validated": False,
        "interpretation": (
            "Student-t interval under an IID model for the observed geographic units; "
            "not a survey-design confidence interval and not validated for population inference."
        ),
    }


@router.get("/metadata")
async def statistical_metadata(
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    result = await db.execute(
        select(
            EducationObservation.source_edition,
            EducationObservation.academic_year,
            EducationObservation.discipline,
            EducationObservation.gender,
            EducationObservation.geography_name,
            EducationObservation.geography_level,
        )
        .where(EducationObservation.source_edition.is_not(None))
        .distinct()
    )
    years_by_edition: dict[str, set[str]] = {}
    categories_by_edition: dict[str, set[str]] = {}
    genders_by_edition: dict[str, set[str]] = {}
    geographies_by_edition: dict[str, set[str]] = {}
    for edition, year, category, gender, geography, geography_level in result.all():
        years_by_edition.setdefault(edition, set()).add(year)
        if category:
            categories_by_edition.setdefault(edition, set()).add(category)
        if gender:
            genders_by_edition.setdefault(edition, set()).add(gender)
        if geography and geography_level == "state_or_ut":
            geographies_by_edition.setdefault(edition, set()).add(geography)

    workforce_source_filter = (
        DatasetIngestion.source_id == PLFS_SOURCE_ID
    )
    workforce_count = await db.scalar(
        select(func.count(WorkforceObservation.id))
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(workforce_source_filter)
    )
    workforce_periods_result = await db.execute(
        select(WorkforceObservation.period)
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(workforce_source_filter)
        .distinct()
        .order_by(WorkforceObservation.period)
    )
    workforce_geography_count = await db.scalar(
        select(func.count(func.distinct(WorkforceObservation.geography_name)))
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(workforce_source_filter)
    )
    workforce_dimensions_result = await db.execute(
        select(
            WorkforceObservation.age_group,
            WorkforceObservation.rural_urban,
            WorkforceObservation.gender,
            WorkforceObservation.geography_level,
        )
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(workforce_source_filter)
        .distinct()
    )
    workforce_dimensions = workforce_dimensions_result.all()
    workforce_periods = [
        period for (period,) in workforce_periods_result.all()
    ]
    workforce_available = bool(workforce_count)
    forecast_run_count = await db.scalar(select(func.count(ForecastRun.id)))
    skill_gap_count = await db.scalar(select(func.count(SkillGapObservation.id)))
    minimum_forecast_periods = 4
    return {
        "education": {
            "indicators": [
                {"name": "ger", "unit": "percent", "label": "Gross enrolment ratio"},
                {"name": "gpi", "unit": "ratio", "label": "Gender parity index"},
            ],
            "report_editions": [
                {
                    "id": edition,
                    "academic_years": sorted(years),
                    "categories": sorted(categories_by_edition.get(edition, set())),
                    "genders": sorted(genders_by_edition.get(edition, set())),
                    "geographies": sorted(geographies_by_edition.get(edition, set())),
                }
                for edition, years in sorted(years_by_edition.items())
            ],
            "dimensions": [
                "report_edition",
                "geography",
                "geography_level",
                "category",
                "gender",
                "academic_year",
            ],
        },
        "workforce": {
            "available": workforce_available,
            "observation_count": int(workforce_count or 0),
            "geography_count": int(workforce_geography_count or 0),
            "reference_periods": workforce_periods,
            "record_type": "source_reported_aggregate",
            "source": "MoSPI PLFS Annual Report 2025",
            "dimensions": {
                "age_groups": sorted(
                    {age for age, _, _, _ in workforce_dimensions if age}
                ),
                "rural_urban": sorted(
                    {area for _, area, _, _ in workforce_dimensions if area}
                ),
                "genders": sorted(
                    {gender for _, _, gender, _ in workforce_dimensions if gender}
                ),
                "geography_levels": sorted(
                    {level for _, _, _, level in workforce_dimensions if level}
                ),
            },
            "indicators": [
                {
                    "name": "lfpr",
                    "field": "participation_rate",
                    "unit": "percent",
                    "label": "Labour Force Participation Rate",
                },
                {
                    "name": "wpr",
                    "field": "employment_to_population_ratio",
                    "unit": "percent",
                    "label": "Worker Population Ratio",
                },
                {
                    "name": "unemployment_rate",
                    "field": "unemployment_rate",
                    "unit": "percent",
                    "label": "Unemployment Rate",
                },
            ],
            "microdata_available": False,
            "limitations": [
                "Only source-reported aggregates are loaded; unit-level survey records are unavailable.",
                "Published RSE tables are not included, so design-adjusted uncertainty is unavailable.",
                "The source-reported All India value is distinct from a simple average of state estimates.",
            ],
        },
        "forecasting": {
            "available": False,
            "workforce_periods_available": len(workforce_periods),
            "minimum_periods_required": minimum_forecast_periods,
            "persisted_runs": int(forecast_run_count or 0),
            "reason": (
                f"Only {len(workforce_periods)} compatible workforce reference period(s) "
                f"({', '.join(workforce_periods) or 'none'}) loaded; chronological "
                f"holdout backtesting requires at least {minimum_forecast_periods} "
                "compatible workforce periods."
            ),
            "education_series_excluded": (
                "AISHE GER and GPI series measure higher-education enrolment only "
                "and are not substituted as workforce or employment forecasts."
            ),
        },
        "skill_gap": {
            "measured_available": False,
            "estimated_proxy_available": False,
            "persisted_observations": int(skill_gap_count or 0),
            "available_supply_indicators": [
                "AISHE GER (%)",
                "AISHE GPI (ratio)",
            ],
            "missing_requirements": [
                "Compatible qualification/discipline graduate counts (education student_count is unloaded)",
                "Validated employer skill-demand, vacancy, sector, or occupation series",
                "Linked education-to-employment microdata or official cross-tabulations",
            ],
            "reason": (
                "Neither measured skill gaps nor validated supply-to-employment proxies "
                "can be computed without compatible qualification supply counts and "
                "employer/sector labour-demand evidence."
            ),
        },
        "survey_design": {
            "available": False,
            "metadata_documented": True,
            "microdata_loaded": False,
            "published_estimates_weighted_by_source": True,
            "weight_variable": "mult (official README describes final weight as MULT/100)",
            "strata_variables": ["bstrm", "strm", "sstrm", "sss"],
            "primary_sampling_unit_variable": "mfsu",
            "additional_design_fields": ["zst", "nsc", "caph", "smallh"],
            "limitation": (
                "PLFS design variables are documented in the official catalog/layout materials, "
                "but unit-level microdata and design fields are not loaded. The imported PLFS "
                "values are published estimates; ECONEXA does not recalculate weights or "
                "produce design-adjusted standard errors or tests."
            ),
        },
        "inference": {
            "education_confidence_intervals": "IID model-based references only",
            "survey_design_adjustment": False,
            "multiple_testing": (
                "No family-wise correction is applied across separate requests; "
                "interpret each comparison in its stated scope."
            ),
        },
    }
@router.get("/education/descriptive")
async def education_descriptive(
    indicator: EducationIndicator = Query(default="ger"),
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    category: str = Query(default="All", min_length=1, max_length=150),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    geography: str | None = Query(default=None, max_length=255),
    gender: str | None = Query(default=None, max_length=20),
    confidence: float = Query(default=0.95, gt=0, lt=1),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    frame = await query_education_frame(
        db,
        indicator=indicator,
        report_edition=report_edition,
        academic_year=academic_year,
        category=category,
        geography_level=geography_level,
        geography=geography,
        gender=gender,
    )
    values = frame["value"] if "value" in frame else pd.Series(dtype=float)
    return {
        "indicator": indicator,
        "unit": "percent" if indicator == "ger" else "ratio",
        "filters": {
            "report_edition": report_edition,
            "academic_year": academic_year,
            "category": category,
            "geography_level": geography_level,
            "geography": geography,
            "gender": gender or ("Both" if indicator == "ger" else None),
        },
        "summary": descriptive_statistics(values),
        "confidence_interval": _confidence_interval(values, confidence),
        "source": "AISHE official report PDF table extracts",
        "data_quality": "Warning",
        "limitations": [
            "These are higher-education indicators, not employment or workforce measures.",
            "Each observation is an aggregate geography-level value; geographic units are not a probability sample.",
            "The confidence interval is an IID model-based reference only, not a population or survey-design estimate.",
            "Source rows rejected during preprocessing (including missing/out-of-range values) are not represented in this loaded-value summary.",
        ],
    }


@router.get("/education/distribution")
async def education_distribution(
    indicator: EducationIndicator = Query(default="ger"),
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    category: str = Query(default="All", min_length=1, max_length=150),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    geography: str | None = Query(default=None, max_length=255),
    gender: str | None = Query(default=None, max_length=20),
    bins: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    frame = await query_education_frame(
        db,
        indicator=indicator,
        report_edition=report_edition,
        academic_year=academic_year,
        category=category,
        geography_level=geography_level,
        geography=geography,
        gender=gender,
    )
    values = frame["value"] if "value" in frame else pd.Series(dtype=float)
    summary = descriptive_statistics(values)
    return {
        "indicator": indicator,
        "unit": "percent" if indicator == "ger" else "ratio",
        "filters": {
            "report_edition": report_edition,
            "academic_year": academic_year,
            "category": category,
            "geography_level": geography_level,
            "geography": geography,
            "gender": gender or ("Both" if indicator == "ger" else None),
        },
        "histogram": histogram_summary(values, bins=bins),
        "quartiles": {
            "q1": summary["q1"],
            "median": summary["median"],
            "q3": summary["q3"],
            "iqr": summary["iqr"],
        },
        "sample_size": summary["count"],
        "methodology": "Histogram of validated, loaded geographic aggregate values; no additional distributional outlier filtering is applied.",
    }


@router.get("/education/frequencies")
async def education_frequencies(
    indicator: EducationIndicator = Query(default="ger"),
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    geography: str | None = Query(default=None, max_length=255),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    statement = select(
        EducationObservation.discipline,
        EducationObservation.gender,
    ).where(
        EducationObservation.source_edition == report_edition,
        EducationObservation.academic_year == academic_year,
        EducationObservation.geography_level == geography_level,
        getattr(EducationObservation, _indicator_column(indicator)).is_not(None),
    )
    if geography is not None:
        statement = statement.where(
            (EducationObservation.geography_name == geography)
            | (EducationObservation.state_code == geography)
        )
    result = await db.execute(statement)
    records = result.all()
    frame = pd.DataFrame.from_records(records, columns=["category", "gender"])
    return {
        "indicator": indicator,
        "report_edition": report_edition,
        "academic_year": academic_year,
        "geography_level": geography_level,
        "geography": geography,
        "record_basis": "source-reported geography-level table rows, not people or institutions",
        "category_frequency": frequency_distribution(frame["category"]),
        "gender_frequency": (
            frequency_distribution(frame["gender"]) if indicator == "ger" else None
        ),
    }


@router.get("/education/regional")
async def education_regional(
    indicator: EducationIndicator = Query(default="ger"),
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    category: str = Query(default="All", min_length=1, max_length=150),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    geography: str | None = Query(default=None, max_length=255),
    gender: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    frame = await query_education_frame(
        db,
        indicator=indicator,
        report_edition=report_edition,
        academic_year=academic_year,
        category=category,
        geography_level=geography_level,
        geography=geography,
        gender=gender,
    )
    if not frame.empty:
        frame = frame.sort_values(["value", "geography"], ascending=[False, True])
    total = len(frame)
    page = frame.iloc[offset : offset + limit]
    return {
        "indicator": indicator,
        "unit": "percent" if indicator == "ger" else "ratio",
        "filters": {
            "report_edition": report_edition,
            "academic_year": academic_year,
            "category": category,
            "geography_level": geography_level,
            "geography": geography,
            "gender": gender or ("Both" if indicator == "ger" else None),
        },
        "results": [
            {"geography": row.geography, "value": row.value}
            for row in page.itertuples(index=False)
        ],
        "page": {"limit": limit, "offset": offset, "total": total},
        "interpretation": "Observed geographic values; comparisons are descriptive and not causal.",
    }


@router.get("/education/associations")
async def education_associations(
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    category: str = Query(default="All", min_length=1, max_length=150),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    confidence: float = Query(default=0.95, gt=0, lt=1),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    filters = {
        "report_edition": report_edition,
        "academic_year": academic_year,
        "category": category,
        "geography_level": geography_level,
    }
    ger_frame = await query_education_frame(
        db,
        indicator="ger",
        **filters,
        gender="Both",
    )
    gpi_frame = await query_education_frame(
        db,
        indicator="gpi",
        **filters,
    )
    ger_frame = ger_frame.dropna(subset=["geography", "value"])
    gpi_frame = gpi_frame.dropna(subset=["geography", "value"])
    if ger_frame["geography"].duplicated().any() or gpi_frame["geography"].duplicated().any():
        raise HTTPException(
            status_code=409,
            detail="Duplicate geography observations prevent GER/GPI matching",
        )

    paired = ger_frame[["geography", "value"]].rename(
        columns={"value": "ger"}
    ).merge(
        gpi_frame[["geography", "value"]].rename(columns={"value": "gpi"}),
        on="geography",
        how="inner",
        validate="one_to_one",
    )
    try:
        analysis = paired_education_association(
            paired,
            confidence=confidence,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return {
        "source": "AISHE",
        "filters": filters,
        "unit": {"ger": "percent", "gpi": "ratio"},
        "matched_geographies": int(len(paired)),
        "unmatched_ger_geographies": int(len(ger_frame) - len(paired)),
        "unmatched_gpi_geographies": int(len(gpi_frame) - len(paired)),
        **analysis,
    }


@router.get("/education/comparison")
async def education_gender_comparison(
    indicator: EducationIndicator = Query(default="ger"),
    report_edition: str = Query(default="aishe-2023-24", min_length=1, max_length=50),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    category: str = Query(default="All", min_length=1, max_length=150),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    first_group: Literal["Female", "Male"] = Query(default="Female"),
    second_group: Literal["Female", "Male"] = Query(default="Male"),
    confidence: float = Query(default=0.95, gt=0, lt=1),
    alpha: float | None = Query(default=None, gt=0, lt=1),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    if indicator != "ger":
        raise HTTPException(
            status_code=422,
            detail="Gender comparison requires GER, which is reported by gender",
        )
    if first_group == second_group:
        raise HTTPException(status_code=422, detail="Comparison groups must differ")

    frame = await query_education_frame(
        db,
        indicator=indicator,
        report_edition=report_edition,
        academic_year=academic_year,
        category=category,
        geography_level=geography_level,
        include_all_genders=True,
    )
    gender_values = frame[frame["gender"].isin([first_group, second_group])]
    first = gender_values[gender_values["gender"] == first_group].set_index("geography")["value"]
    second = gender_values[gender_values["gender"] == second_group].set_index("geography")["value"]
    if first.index.duplicated().any() or second.index.duplicated().any():
        raise HTTPException(
            status_code=409,
            detail="Duplicate geography observations prevent paired gender comparison",
        )

    test_alpha = alpha if alpha is not None else 1 - confidence
    comparison = paired_t_hypothesis(
        first,
        second,
        first_label=first_group,
        second_label=second_group,
        alpha=test_alpha,
    )
    estimate = comparison["effect_estimate"]
    standard_error = comparison["standard_error"]
    interval = comparison["confidence_interval"]
    lower = interval["lower"] if interval else None
    upper = interval["upper"] if interval else None
    p_value = comparison["p_value_raw"]
    degrees_of_freedom = comparison["degrees_of_freedom"]
    effect_size = comparison["effect_size"]

    return {
        "hypothesis_id": "ger_gender_difference",
        "source": "AISHE",
        "indicator": indicator,
        "unit": "percentage points",
        "groups": {"first": first_group, "second": second_group},
        "null_hypothesis": comparison["null_hypothesis"],
        "alternative_hypothesis": comparison["alternative_hypothesis"],
        "filters": {
            "report_edition": report_edition,
            "academic_year": academic_year,
            "category": category,
            "geography_level": geography_level,
        },
        "matched_geographies": int(comparison["sample_size"]),
        "sample_size": comparison["sample_size"],
        "first_valid_count": comparison["first_valid_count"],
        "second_valid_count": comparison["second_valid_count"],
        "first_unmatched_count": comparison["first_unmatched_count"],
        "second_unmatched_count": comparison["second_unmatched_count"],
        "difference_first_minus_second": estimate,
        "standard_error": standard_error,
        "confidence_interval": {
            "confidence_level": 1 - test_alpha,
            "lower": lower,
            "upper": upper,
            "degrees_of_freedom": degrees_of_freedom,
        },
        "paired_t_p_value": p_value,
        "p_value_raw": p_value,
        "p_value_adjusted": None,
        "test_statistic": comparison["test_statistic"],
        "degrees_of_freedom": degrees_of_freedom,
        "alpha": test_alpha,
        "model_decision": comparison["model_decision"],
        "cohen_dz": effect_size["value"] if effect_size else None,
        "effect_size": effect_size,
        "assumption_checks": comparison["assumption_checks"],
        "inference_status": "exploratory_not_population_inference",
        "interpretation": comparison["interpretation"],
        "multiple_testing": (
            "This request tests one pre-specified contrast and has no within-request "
            "multiplicity adjustment. Repeated separate requests are not corrected."
        ),
    }
