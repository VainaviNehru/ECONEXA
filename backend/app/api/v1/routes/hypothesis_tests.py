from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.routes.statistics import query_education_frame
from app.data_science.hypothesis_testing import (
    repeated_measures_hypothesis,
    supported_hypothesis_catalogue,
)
from app.db.session import get_db
from app.models.analytics import WorkforceObservation


router = APIRouter(prefix="/hypothesis-tests", tags=["Hypothesis Testing"])
GeographyLevel = Literal["state_or_ut", "country"]
_CATEGORIES = ["All", "Scheduled Caste", "Scheduled Tribe"]


@router.get("")
async def list_hypotheses(
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    workforce_observations_available = (
        await db.scalar(select(WorkforceObservation.id).limit(1)) is not None
    )
    return {
        "hypotheses": supported_hypothesis_catalogue(),
        "workforce_observations_available": workforce_observations_available,
        "alpha_default": 0.05,
        "survey_design_available": False,
        "survey_design_limitation": (
            "PLFS published aggregates are available, but unit-level microdata and "
            "survey weights, strata, and PSU values are not loaded. Workforce tests "
            "are therefore not run or presented as nationally representative."
        ),
    }


@router.get("/education/categories")
async def test_education_categories(
    report_edition: str = Query(
        default="aishe-2023-24", min_length=1, max_length=50
    ),
    academic_year: str = Query(default="2023-24", min_length=1, max_length=20),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    alpha: float = Query(default=0.05, gt=0, lt=1),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    frame = await query_education_frame(
        db,
        indicator="ger",
        report_edition=report_edition,
        academic_year=academic_year,
        category=None,
        geography_level=geography_level,
        gender="Both",
    )
    if frame.empty:
        raise HTTPException(
            status_code=404,
            detail="No validated GER observations match the selected edition and period",
        )
    if frame.duplicated(["geography", "category"]).any():
        raise HTTPException(
            status_code=409,
            detail="Duplicate geography/category GER rows prevent matched comparisons",
        )

    wide = (
        frame.pivot(index="geography", columns="category", values="value")
        .reindex(columns=_CATEGORIES)
    )
    result = repeated_measures_hypothesis(
        wide,
        factor_name="AISHE category",
        alpha=alpha,
    )
    return {
        "hypothesis_id": "ger_category_differences",
        "indicator": "ger",
        "unit": "percent",
        "source": "AISHE",
        "report_edition": report_edition,
        "academic_year": academic_year,
        "geography_level": geography_level,
        "categories": _CATEGORIES,
        "observed_geographies": int(frame["geography"].nunique()),
        **result,
    }


@router.get("/education/periods")
async def test_education_periods(
    report_edition: str = Query(
        default="aishe-2023-24", min_length=1, max_length=50
    ),
    category: str = Query(default="All", min_length=1, max_length=150),
    gender: Literal["Both", "Female", "Male"] = Query(default="Both"),
    geography_level: GeographyLevel = Query(default="state_or_ut"),
    alpha: float = Query(default=0.05, gt=0, lt=1),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    frame = await query_education_frame(
        db,
        indicator="ger",
        report_edition=report_edition,
        academic_year=None,
        category=category,
        geography_level=geography_level,
        gender=gender,
    )
    if frame.empty:
        raise HTTPException(
            status_code=404,
            detail="No validated GER observations match the selected edition and category",
        )
    if frame.duplicated(["geography", "academic_year"]).any():
        raise HTTPException(
            status_code=409,
            detail="Duplicate geography/year GER rows prevent repeated-period comparisons",
        )

    years = sorted(frame["academic_year"].dropna().unique().tolist())
    if len(years) < 3:
        raise HTTPException(
            status_code=422,
            detail="At least three comparable academic years are required",
        )
    wide = frame.pivot(index="geography", columns="academic_year", values="value").reindex(
        columns=years
    )
    result = repeated_measures_hypothesis(
        wide,
        factor_name="academic year",
        alpha=alpha,
    )
    return {
        "hypothesis_id": "ger_academic_period_differences",
        "indicator": "ger",
        "unit": "percent",
        "source": "AISHE",
        "report_edition": report_edition,
        "category": category,
        "gender": gender,
        "academic_years": years,
        "geography_level": geography_level,
        "observed_geographies": int(frame["geography"].nunique()),
        **result,
    }
