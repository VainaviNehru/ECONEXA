import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PLFSPublishedEstimate(Base):
    __tablename__ = "plfs_published_estimates"

    __table_args__ = (
        UniqueConstraint(
            "ingestion_id",
            "row_hash",
            name="uq_plfs_estimate_ingestion_row_hash",
        ),
        Index(
            "ix_plfs_estimate_indicator_year",
            "indicator_code",
            "year",
        ),
        Index(
            "ix_plfs_estimate_state_year",
            "state",
            "year",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    ingestion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_ingestions.id", ondelete="CASCADE"),
        nullable=False,
    )

    indicator_code: Mapped[int] = mapped_column(Integer, nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(255), nullable=False)

    year_type_code: Mapped[int | None] = mapped_column(Integer)
    year_type: Mapped[str] = mapped_column(String(50), nullable=False)
    year: Mapped[str] = mapped_column(String(30), nullable=False)
    frequency: Mapped[str] = mapped_column(String(30), nullable=False)

    state: Mapped[str] = mapped_column(String(100), nullable=False)
    gender: Mapped[str] = mapped_column(String(30), nullable=False)
    sector: Mapped[str] = mapped_column(String(50), nullable=False)
    age_group: Mapped[str] = mapped_column(String(100), nullable=False)
    weekly_status: Mapped[str] = mapped_column(String(50), nullable=False)
    religion: Mapped[str] = mapped_column(String(100), nullable=False)
    social_group: Mapped[str] = mapped_column(String(100), nullable=False)
    general_education: Mapped[str] = mapped_column(String(150), nullable=False)

    value: Mapped[Decimal | None] = mapped_column(Numeric(14, 5), nullable=True)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)

    row_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_row: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
