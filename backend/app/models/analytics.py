import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WorkforceObservation(Base):
    __tablename__ = "workforce_observations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ingestion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_ingestions.id", ondelete="CASCADE"), nullable=False
    )
    geography_level: Mapped[str] = mapped_column(String(20), nullable=False)
    state_code: Mapped[str | None] = mapped_column(String(20))
    geography_name: Mapped[str | None] = mapped_column(String(255))
    district_code: Mapped[str | None] = mapped_column(String(30))
    rural_urban: Mapped[str | None] = mapped_column(String(20))
    gender: Mapped[str | None] = mapped_column(String(20))
    age_group: Mapped[str | None] = mapped_column(String(50))
    education_level: Mapped[str | None] = mapped_column(String(100))
    sector: Mapped[str | None] = mapped_column(String(100))
    period: Mapped[str] = mapped_column(String(50), nullable=False)
    observation_date: Mapped[date | None] = mapped_column(Date)
    workforce_population: Mapped[int | None] = mapped_column(Integer)
    employed_count: Mapped[int | None] = mapped_column(Integer)
    unemployed_count: Mapped[int | None] = mapped_column(Integer)
    labour_force_count: Mapped[int | None] = mapped_column(Integer)
    participation_rate: Mapped[float | None] = mapped_column(Numeric(8, 5))
    unemployment_rate: Mapped[float | None] = mapped_column(Numeric(8, 5))
    employment_to_population_ratio: Mapped[float | None] = mapped_column(Numeric(8, 5))
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    source_notes: Mapped[str | None] = mapped_column(Text)


class EducationObservation(Base):
    __tablename__ = "education_observations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ingestion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_ingestions.id", ondelete="CASCADE"), nullable=False
    )
    geography_level: Mapped[str] = mapped_column(String(20), nullable=False)
    state_code: Mapped[str | None] = mapped_column(String(255))
    district_code: Mapped[str | None] = mapped_column(String(30))
    geography_name: Mapped[str | None] = mapped_column(String(255))
    source_edition: Mapped[str | None] = mapped_column(String(50))
    institution_type: Mapped[str | None] = mapped_column(String(100))
    discipline: Mapped[str | None] = mapped_column(String(150))
    qualification_level: Mapped[str | None] = mapped_column(String(100))
    gender: Mapped[str | None] = mapped_column(String(20))
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    student_count: Mapped[int | None] = mapped_column(Integer)
    institution_count: Mapped[int | None] = mapped_column(Integer)
    gross_enrolment_ratio: Mapped[float | None] = mapped_column(Numeric(8, 5))
    gender_parity_index: Mapped[float | None] = mapped_column(Numeric(8, 5))
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    source_notes: Mapped[str | None] = mapped_column(Text)


class SkillGapObservation(Base):
    __tablename__ = "skill_gap_observations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    geography_level: Mapped[str] = mapped_column(String(20), nullable=False)
    state_code: Mapped[str | None] = mapped_column(String(20))
    sector: Mapped[str | None] = mapped_column(String(100))
    qualification_level: Mapped[str | None] = mapped_column(String(100))
    occupation: Mapped[str | None] = mapped_column(String(150))
    period: Mapped[str] = mapped_column(String(50), nullable=False)
    indicator_type: Mapped[str] = mapped_column(String(20), nullable=False)
    indicator_value: Mapped[float | None] = mapped_column(Numeric(12, 6))
    confidence_low: Mapped[float | None] = mapped_column(Numeric(12, 6))
    confidence_high: Mapped[float | None] = mapped_column(Numeric(12, 6))
    method: Mapped[str] = mapped_column(Text, nullable=False)
    source_ingestion_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    limitations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
