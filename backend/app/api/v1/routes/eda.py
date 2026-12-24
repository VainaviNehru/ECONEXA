import math
from typing import Literal

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.data_science.education_eda import (
    education_distribution,
    education_indicator_summary,
    education_outlier_summary,
    education_time_series,
)
from app.data_science.statistics import descriptive_statistics
from app.data_science.workforce_analysis import (
    cluster_workforce_regions,
    compare_workforce_groups,
    workforce_indicator_correlations,
    workforce_outlier_summary,
)
from app.db.session import get_db
from app.models.analytics import EducationObservation, WorkforceObservation
from app.models.source import DatasetIngestion
from app.pipelines.loading.plfs import OFFICIAL_REPORT_URL, PLFS_SOURCE_ID


router = APIRouter(prefix="/eda", tags=["EDA"])

WORKFORCE_INDICATOR_FIELDS = {
    "lfpr": WorkforceObservation.participation_rate,
    "wpr": WorkforceObservation.employment_to_population_ratio,
    "unemployment_rate": WorkforceObservation.unemployment_rate,
}
WORKFORCE_GROUP_VALUES = {
    "gender": {"female", "male", "person"},
    "rural_urban": {"all", "rural", "urban"},
    "age_group": {
        "all ages",
        "15-29 years",
        "15-59 years",
        "15 years and above",
    },
}


def _workforce_rows_statement(
    *,
    period: str,
    age_group: str,
    rural_urban: str,
    gender: str,
    exclude_dimension: str | None = None,
):
    filters = [
        DatasetIngestion.source_id == PLFS_SOURCE_ID,
        WorkforceObservation.period == period,
        WorkforceObservation.geography_level == "state_or_ut",
    ]
    dimension_values = {
        "age_group": age_group,
        "rural_urban": rural_urban,
        "gender": gender,
    }
    for dimension, value in dimension_values.items():
        if dimension != exclude_dimension:
            filters.append(getattr(WorkforceObservation, dimension) == value)
    return (
        select(WorkforceObservation)
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(*filters)
        .order_by(WorkforceObservation.geography_name, WorkforceObservation.state_code)
    )


def _education_frame(rows) -> object:
    records = [
        {
            "geography": row.geography_name or row.state_code,
            "geography_level": row.geography_level,
            "category": row.discipline,
            "gender": row.gender,
            "academic_year": row.academic_year,
            "source_edition": row.source_edition,
            "ger": float(row.gross_enrolment_ratio)
            if row.gross_enrolment_ratio is not None
            else None,
            "gpi": float(row.gender_parity_index)
            if row.gender_parity_index is not None
            else None,
        }
        for row in rows
    ]
    return pd.DataFrame.from_records(
        records,
        columns=[
            "geography",
            "geography_level",
            "category",
            "gender",
            "academic_year",
            "source_edition",
            "ger",
            "gpi",
        ],
    )


@router.get("/education")
async def education_eda(
    indicator: str = Query(default="ger", pattern="^(ger|gpi)$"),
    geography: str | None = None,
    category: str | None = None,
    academic_year: str | None = None,
    report_edition: str = "aishe-2023-24",
    geography_level: Literal["state_or_ut", "country"] = "state_or_ut",
    gender: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    statement = select(EducationObservation)
    indicator_field = (
        EducationObservation.gross_enrolment_ratio
        if indicator == "ger"
        else EducationObservation.gender_parity_index
    )
    statement = statement.where(indicator_field.is_not(None))
    statement = statement.where(
        EducationObservation.geography_level == geography_level
    )
    if geography:
        statement = statement.where(
            (EducationObservation.geography_name == geography)
            | (EducationObservation.state_code == geography)
        )
    if category:
        statement = statement.where(EducationObservation.discipline == category)
    if academic_year:
        statement = statement.where(
            EducationObservation.academic_year == academic_year
        )
    statement = statement.where(
        EducationObservation.source_edition == report_edition
    )
    if gender:
        statement = statement.where(EducationObservation.gender == gender)

    result = await db.execute(statement)
    frame = _education_frame(result.scalars().all())
    indicator_column = indicator

    if frame.empty:
        return {
            "indicator": indicator,
            "filters": {
                "geography": geography,
                "category": category,
                "academic_year": academic_year,
                "report_edition": report_edition,
                "geography_level": geography_level,
                "gender": gender,
            },
            "summary": education_indicator_summary(
                pd.DataFrame(columns=[indicator_column]),
                indicator=indicator,
            ),
            "by_geography": [],
            "by_category": [],
            "time_series": [],
            "outliers": education_outlier_summary(
                pd.DataFrame(columns=[indicator_column]),
                indicator=indicator,
            ),
            "source": f"AISHE report edition {report_edition}",
            "reference_periods": [],
            "limitations": [
                "GER and GPI describe higher education and not employment outcomes.",
                "Values above source quality thresholds were excluded during import.",
            ],
        }

    return {
        "indicator": indicator,
        "filters": {
            "geography": geography,
            "category": category,
            "academic_year": academic_year,
            "report_edition": report_edition,
            "geography_level": geography_level,
            "gender": gender,
        },
        "summary": education_indicator_summary(frame, indicator=indicator),
        "by_geography": education_distribution(
            frame,
            indicator=indicator,
            group_column="geography",
        ),
        "by_category": education_distribution(
            frame,
            indicator=indicator,
            group_column="category",
        ),
        "time_series": education_time_series(frame, indicator=indicator),
        "outliers": education_outlier_summary(frame, indicator=indicator),
        "source": f"AISHE report edition {report_edition}",
        "reference_periods": sorted(frame["academic_year"].dropna().unique().tolist()),
        "limitations": [
            "GER and GPI describe higher education and not employment outcomes.",
            "Cross-period and cross-category comparisons require compatible populations.",
        ],
    }


@router.get("/workforce")
async def workforce_eda(
    indicator: Literal[
        "lfpr", "wpr", "unemployment_rate"
    ] = Query(default="lfpr"),
    period: Literal["2025"] = Query(default="2025"),
    age_group: Literal[
        "all ages", "15-29 years", "15-59 years", "15 years and above"
    ] = Query(default="all ages"),
    rural_urban: Literal["all", "rural", "urban"] = Query(default="all"),
    gender: Literal["person", "female", "male"] = Query(default="person"),
    geography_level: Literal["state_or_ut", "country"] = Query(
        default="state_or_ut"
    ),
    geography: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    value_field = WORKFORCE_INDICATOR_FIELDS[indicator]
    filters = [
        DatasetIngestion.source_id == PLFS_SOURCE_ID,
        WorkforceObservation.period == period,
        WorkforceObservation.age_group == age_group,
        WorkforceObservation.rural_urban == rural_urban,
        WorkforceObservation.gender == gender,
        WorkforceObservation.geography_level == geography_level,
    ]
    if geography:
        filters.append(
            (WorkforceObservation.geography_name == geography)
            | (WorkforceObservation.state_code == geography)
        )

    base = (
        select(WorkforceObservation)
        .join(
            DatasetIngestion,
            WorkforceObservation.ingestion_id == DatasetIngestion.id,
        )
        .where(*filters)
    )
    total_result = await db.scalar(
        select(func.count()).select_from(base.subquery())
    )
    valid_statement = base.where(value_field.is_not(None))
    valid_result = await db.scalar(
        select(func.count()).select_from(valid_statement.subquery())
    )
    summary_values_result = await db.execute(
        valid_statement.with_only_columns(
            WorkforceObservation.geography_name,
            WorkforceObservation.state_code,
            value_field,
        )
    )
    summary_rows = summary_values_result.all()
    distribution_records = [
        {
            "geography": geography or state_code,
            "value": float(value),
        }
        for geography, state_code, value in summary_rows
        if value is not None and math.isfinite(float(value))
    ]
    summary = descriptive_statistics(
        pd.Series(
            [record["value"] for record in distribution_records],
            dtype="float64",
        )
    )
    can_rank = geography_level == "state_or_ut" and geography is None
    ranks: dict[str, tuple[int, int]] = {}
    if can_rank:
        values = [record["value"] for record in distribution_records]
        for record in distribution_records:
            value = record["value"]
            ranks[str(record["geography"])] = (
                1 + sum(other < value for other in values),
                1 + sum(other > value for other in values),
            )
    rows_result = await db.execute(
        valid_statement.order_by(WorkforceObservation.geography_name)
        .limit(limit)
        .offset(offset)
    )
    rows = rows_result.scalars().all()
    value_labels = {
        "lfpr": "Labour Force Participation Rate",
        "wpr": "Worker Population Ratio",
        "unemployment_rate": "Unemployment Rate",
    }
    return {
        "indicator": indicator,
        "indicator_label": value_labels[indicator],
        "unit": "percent",
        "source": "MoSPI, PLFS Annual Report 2025",
        "source_url": OFFICIAL_REPORT_URL,
        "reference_period": "January-December 2025",
        "filters": {
            "period": period,
            "age_group": age_group,
            "rural_urban": rural_urban,
            "gender": gender,
            "geography_level": geography_level,
            "geography": geography,
        },
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total_observations": int(total_result or 0),
            "valid_observations": int(valid_result or 0),
            "returned_observations": len(rows),
            "missing_indicator_observations": int(
                (total_result or 0) - (valid_result or 0)
            ),
        },
        "summary": summary,
        "summary_scope": (
            "Descriptive distribution of all valid filtered geography-level published rates; "
            "unweighted across geographies and not a national population estimate."
        ),
        "outliers": workforce_outlier_summary(distribution_records),
        "ranking_scope": (
            "Complete filtered state/UT distribution; equal values share ranks."
            if can_rank
            else "Unavailable for a single geography or the country-level estimate."
        ),
        "records": [
            {
                "geography": row.geography_name or row.state_code,
                "geography_level": row.geography_level,
                "state_code": row.state_code,
                "value": float(getattr(row, value_field.key)),
                "unit": row.unit,
                "source_notes": row.source_notes,
                "rank_low_to_high": (
                    ranks[str(row.geography_name or row.state_code)][0]
                    if can_rank
                    else None
                ),
                "rank_high_to_low": (
                    ranks[str(row.geography_name or row.state_code)][1]
                    if can_rank
                    else None
                ),
            }
            for row in rows
        ],
        "limitations": [
            "Values are source-reported estimates; ECONEXA did not recalculate survey weights.",
            "Only published state/UT and All India aggregates are loaded; respondent microdata are not loaded.",
            "Published RSE tables are not part of this dataset, so sample sizes and design-adjusted uncertainty are unavailable.",
            "Use the official All India published estimate for national values; do not average state rates.",
            "District, education, sector and occupation breakdowns are not available in these loaded tables.",
        ],
    }


@router.get("/workforce/comparison")
async def workforce_group_comparison(
    dimension: Literal["gender", "rural_urban", "age_group"] = Query(
        default="gender"
    ),
    first_group: str = Query(..., min_length=1, max_length=50),
    second_group: str = Query(..., min_length=1, max_length=50),
    indicator: Literal["lfpr", "wpr", "unemployment_rate"] = Query(
        default="lfpr"
    ),
    period: Literal["2025"] = Query(default="2025"),
    age_group: Literal[
        "all ages", "15-29 years", "15-59 years", "15 years and above"
    ] = Query(default="all ages"),
    rural_urban: Literal["all", "rural", "urban"] = Query(default="all"),
    gender: Literal["person", "female", "male"] = Query(default="person"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    if first_group not in WORKFORCE_GROUP_VALUES[dimension]:
        raise HTTPException(status_code=422, detail="Unsupported first comparison group")
    if second_group not in WORKFORCE_GROUP_VALUES[dimension]:
        raise HTTPException(status_code=422, detail="Unsupported second comparison group")
    if first_group == second_group:
        raise HTTPException(status_code=422, detail="Comparison groups must be different")

    statement = _workforce_rows_statement(
        period=period,
        age_group=age_group,
        rural_urban=rural_urban,
        gender=gender,
        exclude_dimension=dimension,
    )
    result = await db.execute(statement)
    rows = result.scalars().all()
    value_field = WORKFORCE_INDICATOR_FIELDS[indicator]
    records = [
        {
            "geography_key": row.state_code or row.geography_name,
            "geography": row.geography_name or row.state_code,
            "group_value": getattr(row, dimension),
            "indicator_value": (
                float(getattr(row, value_field.key))
                if getattr(row, value_field.key) is not None
                else None
            ),
        }
        for row in rows
    ]
    available_groups = {record["group_value"] for record in records}
    if first_group not in available_groups or second_group not in available_groups:
        raise HTTPException(
            status_code=404,
            detail="One or both comparison groups have no published observations for these filters",
        )
    try:
        comparison = compare_workforce_groups(
            records,
            dimension=dimension,
            first_group=first_group,
            second_group=second_group,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return {
        "indicator": indicator,
        "unit": "percentage_points",
        "source": "MoSPI, PLFS Annual Report 2025",
        "source_url": OFFICIAL_REPORT_URL,
        "reference_period": "January-December 2025",
        "filters": {
            "period": period,
            "dimension": dimension,
            "age_group": age_group if dimension != "age_group" else None,
            "rural_urban": rural_urban if dimension != "rural_urban" else None,
            "gender": gender if dimension != "gender" else None,
        },
        **comparison,
        "limitations": [
            "Differences compare source-published aggregate rates; geography is not an individual-level sample.",
            "No p-values, confidence intervals or population inference are provided because PLFS design fields and design-adjusted variances are unavailable.",
            "The state/UT comparison is descriptive and does not establish causation or practical importance.",
        ],
    }


@router.get("/workforce/relationships")
async def workforce_relationships(
    period: Literal["2025"] = Query(default="2025"),
    age_group: Literal[
        "all ages", "15-29 years", "15-59 years", "15 years and above"
    ] = Query(default="all ages"),
    rural_urban: Literal["all", "rural", "urban"] = Query(default="all"),
    gender: Literal["person", "female", "male"] = Query(default="person"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    result = await db.execute(
        _workforce_rows_statement(
            period=period,
            age_group=age_group,
            rural_urban=rural_urban,
            gender=gender,
        )
    )
    rows = result.scalars().all()
    records = [
        {
            "geography_key": row.state_code or row.geography_name,
            "geography": row.geography_name or row.state_code,
            "lfpr": (
                float(row.participation_rate)
                if row.participation_rate is not None
                else None
            ),
            "wpr": (
                float(row.employment_to_population_ratio)
                if row.employment_to_population_ratio is not None
                else None
            ),
            "unemployment_rate": (
                float(row.unemployment_rate)
                if row.unemployment_rate is not None
                else None
            ),
        }
        for row in rows
    ]
    try:
        analysis = workforce_indicator_correlations(records)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "source": "MoSPI, PLFS Annual Report 2025",
        "source_url": OFFICIAL_REPORT_URL,
        "reference_period": "January-December 2025",
        "unit": "percent",
        "filters": {
            "period": period,
            "age_group": age_group,
            "rural_urban": rural_urban,
            "gender": gender,
            "geography_level": "state_or_ut",
        },
        **analysis,
    }


@router.get("/workforce/clusters")
async def workforce_region_clusters(
    period: Literal["2025"] = Query(default="2025"),
    age_group: Literal[
        "all ages", "15-29 years", "15-59 years", "15 years and above"
    ] = Query(default="all ages"),
    rural_urban: Literal["all", "rural", "urban"] = Query(default="all"),
    gender: Literal["person", "female", "male"] = Query(default="person"),
    cluster_count: int = Query(default=3, ge=2, le=6),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    result = await db.execute(
        _workforce_rows_statement(
            period=period,
            age_group=age_group,
            rural_urban=rural_urban,
            gender=gender,
        )
    )
    rows = result.scalars().all()
    records = [
        {
            "geography_key": row.state_code or row.geography_name,
            "geography": row.geography_name or row.state_code,
            "lfpr": (
                float(row.participation_rate)
                if row.participation_rate is not None
                else None
            ),
            "wpr": (
                float(row.employment_to_population_ratio)
                if row.employment_to_population_ratio is not None
                else None
            ),
            "unemployment_rate": (
                float(row.unemployment_rate)
                if row.unemployment_rate is not None
                else None
            ),
        }
        for row in rows
    ]
    try:
        return {
            "source": "MoSPI, PLFS Annual Report 2025",
            "source_url": OFFICIAL_REPORT_URL,
            "reference_period": "January-December 2025",
            "filters": {
                "period": period,
                "age_group": age_group,
                "rural_urban": rural_urban,
                "gender": gender,
                "geography_level": "state_or_ut",
            },
            **cluster_workforce_regions(records, cluster_count=cluster_count),
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
