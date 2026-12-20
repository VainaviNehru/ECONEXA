import hashlib
import math
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import EducationObservation
from app.models.source import DataImportRun, DatasetIngestion, DataSource


AISHE_SOURCE_ID = uuid.UUID("e2367e2c-773d-4d5d-926d-0bd798165a90")


def _report_edition_groups(
    frame: pd.DataFrame,
    *,
    dataset_key: str,
) -> dict[tuple, dict[str, int]]:
    is_gpi = dataset_key == "aishe-gpi"
    value_column = "gpi" if is_gpi else "ger"
    groups: dict[tuple, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    seen_keys: set[tuple] = set()

    for row in frame.to_dict(orient="records"):
        value = row[value_column]
        if pd.isna(value):
            continue
        numeric_value = float(value)
        if (
            not math.isfinite(numeric_value)
            or numeric_value < 0
            or numeric_value > (10 if is_gpi else 100)
        ):
            continue

        source_edition = str(row["source_id"]).strip()
        geography = str(row["geography"]).strip()
        category = str(row["category"]).strip()
        academic_year = str(row["academic_year"]).strip()
        gender = str(row.get("gender") or "").strip() or None
        deduplication_key = (
            source_edition,
            geography,
            category,
            academic_year,
        )
        if not is_gpi:
            deduplication_key += (gender,)
        if deduplication_key in seen_keys:
            continue
        seen_keys.add(deduplication_key)

        observation_key = (
            geography,
            category,
            academic_year,
            None if is_gpi else gender,
            round(numeric_value, 5),
        )
        groups[observation_key][source_edition] += 1

    return {key: dict(editions) for key, editions in groups.items()}


def _observation_edition_key(
    observation: EducationObservation,
    *,
    dataset_key: str,
) -> tuple:
    is_gpi = dataset_key == "aishe-gpi"
    value = (
        observation.gender_parity_index
        if is_gpi
        else observation.gross_enrolment_ratio
    )
    if value is None:
        raise RuntimeError("Imported education observation has no indicator value")
    return (
        observation.geography_name or observation.state_code,
        observation.discipline,
        observation.academic_year,
        None if is_gpi else observation.gender,
        round(float(value), 5),
    )


async def _backfill_report_editions(
    db: AsyncSession,
    *,
    ingestion_id: uuid.UUID,
    frame: pd.DataFrame,
    dataset_key: str,
) -> int:
    expected = _report_edition_groups(frame, dataset_key=dataset_key)
    result = await db.execute(
        select(EducationObservation).where(
            EducationObservation.ingestion_id == ingestion_id
        )
    )
    observations = list(result.scalars().all())
    actual: dict[tuple, list[EducationObservation]] = defaultdict(list)
    for observation in observations:
        actual[
            _observation_edition_key(observation, dataset_key=dataset_key)
        ].append(observation)

    if set(expected) != set(actual):
        raise RuntimeError(
            "Cannot backfill report edition: processed and imported observation keys differ"
        )

    updated = 0
    for key, edition_counts in expected.items():
        matching = actual[key]
        if len(matching) != sum(edition_counts.values()):
            raise RuntimeError(
                "Cannot backfill report edition: processed and imported row counts differ"
            )
        matching.sort(key=lambda observation: str(observation.id))
        existing_counts: dict[str, int] = defaultdict(int)
        unassigned: list[EducationObservation] = []
        for observation in matching:
            if observation.source_edition is None:
                unassigned.append(observation)
            else:
                existing_counts[observation.source_edition] += 1
        if any(
            existing_counts[edition] > expected_count
            for edition, expected_count in edition_counts.items()
        ) or any(edition not in edition_counts for edition in existing_counts):
            raise RuntimeError(
                "Cannot backfill report edition: stored provenance conflicts with source rows"
            )

        remaining = {
            edition: count - existing_counts.get(edition, 0)
            for edition, count in edition_counts.items()
        }
        cursor = 0
        for edition, count in sorted(remaining.items()):
            for observation in unassigned[cursor : cursor + count]:
                observation.source_edition = edition
                updated += 1
            cursor += count
        if cursor != len(unassigned):
            raise RuntimeError(
                "Cannot backfill report edition: unassigned row counts do not match"
            )

    return updated


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def load_aishe_education_table(
    db: AsyncSession,
    *,
    csv_path: Path,
    dataset_key: str,
    original_filename: str,
    processing_version: str,
) -> DataImportRun:
    if not csv_path.is_file():
        raise FileNotFoundError(csv_path)

    frame = pd.read_csv(csv_path)
    checksum = sha256_file(csv_path)

    required = (
        ["source_id", "report_page", "geography", "geography_level", "category", "academic_year", "gpi"]
        if dataset_key == "aishe-gpi"
        else [
            "source_id",
            "report_page",
            "geography",
            "geography_level",
            "category",
            "gender",
            "academic_year",
            "ger",
        ]
    )
    missing_columns = [column for column in required if column not in frame.columns]
    if missing_columns:
        raise ValueError(f"Missing required processed columns: {missing_columns}")

    source_result = await db.execute(
        select(DataSource).where(DataSource.id == AISHE_SOURCE_ID)
    )
    source = source_result.scalar_one_or_none()
    if source is None:
        raise RuntimeError("AISHE source metadata is not registered")

    existing_run = await db.execute(
        select(DataImportRun).where(
            DataImportRun.source_id == AISHE_SOURCE_ID,
            DataImportRun.dataset_key == dataset_key,
            DataImportRun.sha256 == checksum,
            DataImportRun.import_status == "completed",
        )
    )
    existing = existing_run.scalar_one_or_none()
    if existing is not None:
        updated_editions = 0
        if existing.ingestion_id is not None:
            updated_editions = await _backfill_report_editions(
                db,
                ingestion_id=existing.ingestion_id,
                frame=frame,
                dataset_key=dataset_key,
            )
        existing.report = {
            **existing.report,
            "rerun_result": "already_imported",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "report_edition_rows_backfilled": updated_editions,
        }
        await db.commit()
        return existing

    run = DataImportRun(
        source_id=AISHE_SOURCE_ID,
        dataset_key=dataset_key,
        original_filename=original_filename,
        sha256=checksum,
        processing_version=processing_version,
        validation_status="Warning",
        import_status="running",
        record_count=len(frame),
        inserted_count=0,
        rejected_count=0,
        report={"warnings": ["Outlier and missing-value flags retained for review"]},
    )
    db.add(run)
    await db.flush()

    ingestion = DatasetIngestion(
        source_id=AISHE_SOURCE_ID,
        checksum_sha256=checksum,
        file_format="csv",
        raw_uri=str(csv_path),
        row_count=len(frame),
        quality_status="warning",
        schema_snapshot={
            "required_columns": required,
            "dataset_key": dataset_key,
        },
        limitations={
            "source_type": "PDF-extracted AISHE report table",
            "raw_observation_status": "unreconciled",
        },
    )
    db.add(ingestion)
    await db.flush()
    run.ingestion_id = ingestion.id

    inserted = 0
    rejected = 0
    rejection_reasons: dict[str, int] = {}
    seen_keys: set[tuple] = set()
    batch: list[EducationObservation] = []

    for row in frame.to_dict(orient="records"):
        geography = str(row["geography"]).strip()
        category = str(row["category"]).strip()
        academic_year = str(row["academic_year"]).strip()
        gender = str(row.get("gender") or "").strip() or None
        source_id = str(row["source_id"]).strip()

        if dataset_key == "aishe-gpi":
            value = row["gpi"]
            if pd.isna(value):
                rejected += 1
                rejection_reasons["missing_gpi"] = rejection_reasons.get("missing_gpi", 0) + 1
                continue
            numeric_value = float(value)
            if not math.isfinite(numeric_value) or numeric_value < 0 or numeric_value > 10:
                rejected += 1
                rejection_reasons["invalid_gpi"] = rejection_reasons.get("invalid_gpi", 0) + 1
                continue
            key = (source_id, geography, category, academic_year)
            gross_enrolment_ratio = None
            gender_parity_index = numeric_value
        else:
            value = row["ger"]
            if pd.isna(value):
                rejected += 1
                rejection_reasons["missing_ger"] = rejection_reasons.get("missing_ger", 0) + 1
                continue
            numeric_value = float(value)
            if not math.isfinite(numeric_value) or numeric_value < 0 or numeric_value > 100:
                rejected += 1
                rejection_reasons["invalid_ger"] = rejection_reasons.get("invalid_ger", 0) + 1
                continue
            key = (source_id, geography, category, gender, academic_year)
            gross_enrolment_ratio = numeric_value
            gender_parity_index = None

        if key in seen_keys:
            rejected += 1
            rejection_reasons["duplicate_key"] = rejection_reasons.get("duplicate_key", 0) + 1
            continue
        seen_keys.add(key)

        observation = EducationObservation(
            ingestion_id=ingestion.id,
            geography_level=str(row["geography_level"]),
            state_code=geography,
            geography_name=geography,
            source_edition=source_id,
            institution_type="Higher Education",
            discipline=category,
            qualification_level=None,
            gender=gender,
            academic_year=academic_year,
            student_count=None,
            institution_count=None,
            gross_enrolment_ratio=gross_enrolment_ratio,
            gender_parity_index=gender_parity_index,
            unit="percent" if dataset_key == "aishe-ger" else "ratio",
            source_notes=f"Extracted from official AISHE PDF report page {row['report_page']}",
        )
        batch.append(observation)

        if len(batch) >= 500:
            db.add_all(batch)
            await db.flush()
            inserted += len(batch)
            batch.clear()

    if batch:
        db.add_all(batch)
        await db.flush()
        inserted += len(batch)

    run.inserted_count = inserted
    run.rejected_count = rejected
    run.import_status = "completed"
    run.validation_status = "warning"
    run.completed_at = datetime.now(timezone.utc)
    run.report = {
        "dataset_key": dataset_key,
        "processing_version": processing_version,
        "sha256": checksum,
        "record_count": len(frame),
        "inserted_count": inserted,
        "rejected_count": rejected,
        "rejection_reasons": rejection_reasons,
        "missing_rows_retained": False,
        "outlier_rows_loaded": False,
    }

    await db.commit()
    return run
