from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.source import DataSource
from app.schemas.source import DataSourceResponse


router = APIRouter(prefix="/sources", tags=["Data Sources"])


@router.get("", response_model=list[DataSourceResponse])
async def list_sources(
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[DataSource]:
    try:
        result = await db.execute(select(DataSource).order_by(DataSource.name).limit(limit))
        return list(result.scalars().all())
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database source registry is unavailable",
        ) from error
