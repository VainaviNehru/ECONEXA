import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ingestion_id: uuid.UUID | None
    source_id: uuid.UUID
    dataset_key: str
    original_filename: str
    sha256: str
    processing_version: str
    validation_status: str
    import_status: str
    record_count: int
    inserted_count: int
    rejected_count: int
    report: dict
    started_at: datetime
    completed_at: datetime | None


class EducationCoverageResponse(BaseModel):
    geography_levels: list[str]
    geographies: list[str]
    academic_years: list[str]
    report_editions: list[str] = []
