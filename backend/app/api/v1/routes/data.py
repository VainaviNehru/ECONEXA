from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.analytics import EducationObservation
from app.models.source import DataImportRun
from app.schemas.data import EducationCoverageResponse, ImportRunResponse


router = APIRouter(prefix="/data", tags=["Dataset Data"])


@router.get("/imports", response_model=list[ImportRunResponse])
async def list_imports(
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[DataImportRun]:
    result = await db.execute(
        select(DataImportRun).order_by(DataImportRun.started_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


@router.get("/education/coverage", response_model=EducationCoverageResponse)
async def education_coverage(db: AsyncSession = Depends(get_db)):
    geography_levels = await db.execute(
        select(EducationObservation.geography_level)
        .distinct()
        .where(EducationObservation.geography_level.is_not(None))
    )
    geographies = await db.execute(
        select(
            func.coalesce(
                EducationObservation.geography_name,
                EducationObservation.state_code,
            )
        )
        .distinct()
        .where(
            func.coalesce(
                EducationObservation.geography_name,
                EducationObservation.state_code,
            ).is_not(None)
        )
    )
    years = await db.execute(
        select(EducationObservation.academic_year)
        .distinct()
        .where(EducationObservation.academic_year.is_not(None))
    )
    editions = await db.execute(
        select(EducationObservation.source_edition)
        .distinct()
        .where(EducationObservation.source_edition.is_not(None))
    )
    return EducationCoverageResponse(
        geography_levels=sorted(value for value, in geography_levels.all() if value),
        geographies=sorted(value for value, in geographies.all() if value),
        academic_years=sorted(value for value, in years.all() if value),
        report_editions=sorted(value for value, in editions.all() if value),
    )
