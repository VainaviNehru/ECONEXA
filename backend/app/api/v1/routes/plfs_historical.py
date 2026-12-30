from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.plfs import PLFSPublishedEstimate


router = APIRouter(prefix="/eda/plfs-historical", tags=["Historical PLFS API"])

PLFS_HISTORICAL_SOURCE = "MoSPI Official PLFS API (api.mospi.gov.in)"
PLFS_HISTORICAL_LIMITATIONS = [
    "These are source-published aggregate API estimates, not respondent-level microdata.",
    "Agriculture Year 2023-24 observations must NOT be pooled directly with the revamped Calendar Year 2025 PLFS methodology without documented harmonization.",
    "Source-provided null values are preserved as JSON null and are never imputed or converted to zero.",
    "Survey weights, strata, PSU identifiers, and design-adjusted standard errors are not included in this API table.",
]


@router.get("/metadata")
async def plfs_historical_metadata(
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    total = int(
        await db.scalar(select(func.count(PLFSPublishedEstimate.id))) or 0
    )
    non_null = int(
        await db.scalar(
            select(func.count(PLFSPublishedEstimate.id)).where(
                PLFSPublishedEstimate.value.is_not(None)
            )
        )
        or 0
    )
    null_count = total - non_null

    indicator_rows = await db.execute(
        select(
            PLFSPublishedEstimate.indicator_code,
            PLFSPublishedEstimate.indicator_name,
        )
        .distinct()
        .order_by(PLFSPublishedEstimate.indicator_code)
    )
    year_type_rows = await db.execute(
        select(PLFSPublishedEstimate.year_type)
        .distinct()
        .order_by(PLFSPublishedEstimate.year_type)
    )
    year_rows = await db.execute(
        select(PLFSPublishedEstimate.year)
        .distinct()
        .order_by(PLFSPublishedEstimate.year)
    )
    state_rows = await db.execute(
        select(PLFSPublishedEstimate.state)
        .distinct()
        .order_by(PLFSPublishedEstimate.state)
    )

    return {
        "source": PLFS_HISTORICAL_SOURCE,
        "available": total > 0,
        "total_observations": total,
        "numeric_observations": non_null,
        "null_observations": null_count,
        "indicators": [
            {"code": code, "name": name} for code, name in indicator_rows.all()
        ],
        "year_types": [value for (value,) in year_type_rows.all()],
        "years": [value for (value,) in year_rows.all()],
        "states": [value for (value,) in state_rows.all()],
        "limitations": PLFS_HISTORICAL_LIMITATIONS,
    }


@router.get("")
async def list_plfs_historical_estimates(
    indicator_code: int | None = Query(default=None, ge=1),
    year_type: str | None = Query(default=None, max_length=50),
    year: str | None = Query(default=None, max_length=30),
    state: str | None = Query(default=None, max_length=100),
    gender: str | None = Query(default=None, max_length=30),
    sector: str | None = Query(default=None, max_length=50),
    age_group: str | None = Query(default=None, max_length=100),
    weekly_status: str | None = Query(default=None, max_length=50),
    religion: str | None = Query(default=None, max_length=100),
    social_group: str | None = Query(default=None, max_length=100),
    general_education: str | None = Query(default=None, max_length=150),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    filters = []
    if indicator_code is not None:
        filters.append(PLFSPublishedEstimate.indicator_code == indicator_code)
    if year_type is not None:
        filters.append(PLFSPublishedEstimate.year_type == year_type)
    if year is not None:
        filters.append(PLFSPublishedEstimate.year == year)
    if state is not None:
        filters.append(PLFSPublishedEstimate.state == state)
    if gender is not None:
        filters.append(PLFSPublishedEstimate.gender == gender)
    if sector is not None:
        filters.append(PLFSPublishedEstimate.sector == sector)
    if age_group is not None:
        filters.append(PLFSPublishedEstimate.age_group == age_group)
    if weekly_status is not None:
        filters.append(PLFSPublishedEstimate.weekly_status == weekly_status)
    if religion is not None:
        filters.append(PLFSPublishedEstimate.religion == religion)
    if social_group is not None:
        filters.append(PLFSPublishedEstimate.social_group == social_group)
    if general_education is not None:
        filters.append(PLFSPublishedEstimate.general_education == general_education)

    base = select(PLFSPublishedEstimate).where(*filters)
    total = int(
        await db.scalar(select(func.count()).select_from(base.subquery())) or 0
    )
    non_null = int(
        await db.scalar(
            select(func.count())
            .select_from(
                base.where(PLFSPublishedEstimate.value.is_not(None)).subquery()
            )
        )
        or 0
    )
    null_count = total - non_null

    rows_result = await db.execute(
        base.order_by(
            PLFSPublishedEstimate.year,
            PLFSPublishedEstimate.state,
            PLFSPublishedEstimate.gender,
            PLFSPublishedEstimate.sector,
            PLFSPublishedEstimate.age_group,
            PLFSPublishedEstimate.weekly_status,
            PLFSPublishedEstimate.religion,
            PLFSPublishedEstimate.social_group,
            PLFSPublishedEstimate.general_education,
            PLFSPublishedEstimate.row_hash,
        )
        .limit(limit)
        .offset(offset)
    )
    rows = rows_result.scalars().all()

    return {
        "source": PLFS_HISTORICAL_SOURCE,
        "filters": {
            "indicator_code": indicator_code,
            "year_type": year_type,
            "year": year,
            "state": state,
            "gender": gender,
            "sector": sector,
            "age_group": age_group,
            "weekly_status": weekly_status,
            "religion": religion,
            "social_group": social_group,
            "general_education": general_education,
        },
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total_observations": total,
            "numeric_observations": non_null,
            "null_observations": null_count,
            "returned_observations": len(rows),
        },
        "records": [
            {
                "indicator_code": row.indicator_code,
                "indicator_name": row.indicator_name,
                "year_type": row.year_type,
                "year": row.year,
                "frequency": row.frequency,
                "state": row.state,
                "gender": row.gender,
                "sector": row.sector,
                "age_group": row.age_group,
                "weekly_status": row.weekly_status,
                "religion": row.religion,
                "social_group": row.social_group,
                "general_education": row.general_education,
                "value": float(row.value) if row.value is not None else None,
                "unit": row.unit,
                "row_hash": row.row_hash,
            }
            for row in rows
        ],
        "limitations": PLFS_HISTORICAL_LIMITATIONS,
    }
