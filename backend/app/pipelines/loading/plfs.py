from datetime import datetime, timezone
from pathlib import Path
import uuid

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import WorkforceObservation
from app.models.source import DataImportRun, DatasetIngestion, DataSource
from app.pipelines.acquisition.files import sha256_file
from app.pipelines.processing.plfs_annual_report import (
    RATE_COLUMNS,
    SOURCE_ID,
    validate_plfs_estimates,
)


PLFS_SOURCE_ID = uuid.UUID("d414a8ed-4a7f-4f0e-a4ec-2d6ad4efb0a8")
PLFS_DATASET_KEY = "plfs-2025-annual-estimates"
PROCESSING_VERSION = "plfs2025-annual-report-v1"
OFFICIAL_REPORT_URL = (
    "https://www.mospi.gov.in/uploads/publications_reports/"
    "publications_reports1780040415321_0624fb13-fb47-40bc-b470-"
    "7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf"
)
REQUIRED_COLUMNS = (
    "source_id",
    "reference_period",
    "geography_name",
    "state_code",
    "geography_level",
    "age_group",
    "rural_urban",
    "gender",
    "period",
    "unit",
    *RATE_COLUMNS,
    "source_page_lfpr",
    "source_page_wpr",
    "source_page_ur",
)


def _nullable_float(value: object) -> float | None:
    if pd.isna(value):
        return None
    return float(value)


async def load_plfs_annual_estimates(
    db: AsyncSession,
    *,
    csv_path: Path,
    report_path: Path,
    processing_version: str = PROCESSING_VERSION,
) -> DataImportRun:
    if not csv_path.is_file():
        raise FileNotFoundError(csv_path)
    if not report_path.is_file():
        raise FileNotFoundError(report_path)

    frame = pd.read_csv(csv_path, dtype={"state_code": "string"})
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in frame]
    if missing_columns:
        raise ValueError(f"Missing processed PLFS columns: {missing_columns}")
    if set(frame["source_id"].dropna().unique()) != {SOURCE_ID}:
        raise ValueError("Processed PLFS rows contain an unexpected source identifier")
    quality = validate_plfs_estimates(frame)
    if quality["status"] == "Failed":
        raise ValueError(f"Processed PLFS data failed validation: {quality}")

    checksum = sha256_file(report_path)
    processed_checksum = sha256_file(csv_path)
    existing_result = await db.execute(
        select(DataImportRun).where(
            DataImportRun.source_id == PLFS_SOURCE_ID,
            DataImportRun.dataset_key == PLFS_DATASET_KEY,
            DataImportRun.sha256 == checksum,
            DataImportRun.processing_version == processing_version,
            DataImportRun.import_status == "completed",
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing is not None:
        if existing.report.get("processed_sha256") != processed_checksum:
            raise ValueError(
                "Processed PLFS CSV changed without a processing-version change"
            )
        existing.report = {
            **existing.report,
            "rerun_result": "already_imported",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        await db.commit()
        return existing

    source_result = await db.execute(
        select(DataSource).where(DataSource.id == PLFS_SOURCE_ID)
    )
    if source_result.scalar_one_or_none() is None:
        raise RuntimeError("PLFS source metadata is not registered")

    run = DataImportRun(
        source_id=PLFS_SOURCE_ID,
        dataset_key=PLFS_DATASET_KEY,
        original_filename=report_path.name,
        sha256=checksum,
        processing_version=processing_version,
        validation_status=quality["status"],
        import_status="running",
        record_count=len(frame),
        inserted_count=0,
        rejected_count=0,
        report={"quality": quality},
    )
    db.add(run)
    await db.flush()

    ingestion = DatasetIngestion(
        source_id=PLFS_SOURCE_ID,
        observation_start=datetime(2025, 1, 1).date(),
        observation_end=datetime(2025, 12, 31).date(),
        checksum_sha256=checksum,
        file_format="pdf",
        raw_uri=OFFICIAL_REPORT_URL,
        row_count=len(frame),
        quality_status=quality["status"].lower(),
        schema_snapshot={
            "dataset_key": PLFS_DATASET_KEY,
            "processed_columns": list(frame.columns),
            "source_tables": ["16.0", "17.0", "18.0"],
            "reference_period": "January-December 2025",
            "geography_levels": sorted(frame["geography_level"].unique().tolist()),
            "age_groups": sorted(frame["age_group"].unique().tolist()),
        },
        limitations={
            "data_basis": "Official published aggregate estimates",
            "microdata_loaded": False,
            "estimates_reweighted_by_econexa": False,
            "rse_tables_loaded": False,
            "design_adjusted_inference_available": False,
            "missing_values_retained": True,
            "source_geography_rows_not_published": ["Chandigarh"],
        },
    )
    db.add(ingestion)
    await db.flush()
    run.ingestion_id = ingestion.id

    observations: list[WorkforceObservation] = []
    for row in frame.to_dict(orient="records"):
        state_code = row["state_code"]
        if pd.isna(state_code):
            state_code = None
        else:
            state_code = str(state_code).zfill(2)
        source_notes = (
            "MoSPI PLFS Annual Report 2025; source-reported usual-status (ps+ss) "
            f"percentages; LFPR Table 16.0 p.{int(row['source_page_lfpr'])}, "
            f"WPR Table 17.0 p.{int(row['source_page_wpr'])}, "
            f"unemployment Table 18.0 p.{int(row['source_page_ur'])}. "
            "Official estimates were not recalculated from unit-level records."
        )
        observations.append(
            WorkforceObservation(
                ingestion_id=ingestion.id,
                geography_level=str(row["geography_level"]),
                state_code=state_code,
                geography_name=str(row["geography_name"]),
                rural_urban=str(row["rural_urban"]),
                gender=str(row["gender"]),
                age_group=str(row["age_group"]),
                period=str(row["period"]),
                observation_date=None,
                workforce_population=None,
                employed_count=None,
                unemployed_count=None,
                labour_force_count=None,
                participation_rate=_nullable_float(row["participation_rate"]),
                unemployment_rate=_nullable_float(row["unemployment_rate"]),
                employment_to_population_ratio=_nullable_float(
                    row["employment_to_population_ratio"]
                ),
                unit="percent",
                source_notes=source_notes,
            )
        )

    db.add_all(observations)
    await db.flush()
    run.inserted_count = len(observations)
    run.import_status = "completed"
    run.completed_at = datetime.now(timezone.utc)
    run.report = {
        "dataset_key": PLFS_DATASET_KEY,
        "processing_version": processing_version,
        "source_sha256": checksum,
        "processed_sha256": processed_checksum,
        "record_count": len(frame),
        "inserted_count": len(observations),
        "rejected_count": 0,
        "quality": quality,
        "data_basis": "Source-reported weighted aggregates, not raw survey records",
        "microdata_loaded": False,
        "limitations": [
            "State rates are published estimates; no respondent-level data are stored.",
            "No counts or design-adjusted standard errors are included in these rows.",
            "Do not average state estimates to construct an All India estimate.",
        ],
    }
    await db.commit()
    return run
