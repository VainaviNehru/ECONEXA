import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StatisticalResult(Base):
    __tablename__ = "statistical_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    result_type: Mapped[str] = mapped_column(String(50), nullable=False)
    method: Mapped[str] = mapped_column(String(100), nullable=False)
    period_start: Mapped[str | None] = mapped_column(String(50))
    period_end: Mapped[str | None] = mapped_column(String(50))
    parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    estimate: Mapped[float | None] = mapped_column(Numeric(18, 10))
    standard_error: Mapped[float | None] = mapped_column(Numeric(18, 10))
    p_value: Mapped[float | None] = mapped_column(Numeric(18, 10))
    confidence_low: Mapped[float | None] = mapped_column(Numeric(18, 10))
    confidence_high: Mapped[float | None] = mapped_column(Numeric(18, 10))
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    target_indicator: Mapped[str] = mapped_column(String(100), nullable=False)
    geography_level: Mapped[str] = mapped_column(String(20), nullable=False)
    geography_code: Mapped[str | None] = mapped_column(String(30))
    training_start: Mapped[str] = mapped_column(String(50), nullable=False)
    training_end: Mapped[str] = mapped_column(String(50), nullable=False)
    validation_method: Mapped[str] = mapped_column(String(100), nullable=False)
    parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    limitations: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ForecastPoint(Base):
    __tablename__ = "forecast_points"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("forecast_runs.id", ondelete="CASCADE"), nullable=False
    )
    forecast_period: Mapped[str] = mapped_column(String(50), nullable=False)
    forecast_value: Mapped[float] = mapped_column(Numeric(18, 10), nullable=False)
    confidence_low: Mapped[float | None] = mapped_column(Numeric(18, 10))
    confidence_high: Mapped[float | None] = mapped_column(Numeric(18, 10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
