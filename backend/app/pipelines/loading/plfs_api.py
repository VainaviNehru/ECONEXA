
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.plfs import PLFSPublishedEstimate
from app.models.source import DataImportRun, DatasetIngestion, DataSource
from app.pipelines.acquisition.files import sha256_file
from app.pipelines.processing.plfs_api import normalize_plfs_api_response


PLFS_SOURCE_ID = uuid.UUID(
    "d414a8ed-4a7f-4f0e-a4ec-2d6ad4efb0a8"
)

PROCESSING_VERSION = "plfs-api-published-aggregates-v1"

PLFS_API_URL = "https://api.mospi.gov.in/api/plfs/getData"


def _safe_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _manifest_checksum(page_hashes: list[dict]) -> str:
    encoded = json.dumps(
        page_hashes,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


async def load_plfs_api_pages(
    db: AsyncSession,
    *,
    page_paths: Sequence[Path],
    indicator_code: int,
    year_type_code: int,
    processing_version: str = PROCESSING_VERSION,
) -> DataImportRun:
    """
    Import a complete, validated collection of paginated PLFS API responses.

    All pages must belong to the same indicator, year type and dataset.
    Partial downloads are rejected before database insertion.
    """

    if not page_paths:
        raise ValueError("At least one PLFS API page is required")

    if len(set(page_paths)) != len(page_paths):
        raise ValueError("Duplicate page paths were supplied")

    if year_type_code not in {1, 2}:
        raise ValueError("Invalid PLFS year type code")

    if not processing_version.strip():
        raise ValueError("Processing version cannot be empty")

    paths = [Path(path) for path in page_paths]

    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    page_results = []
    page_hashes = []

    for path in paths:
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        normalized = normalize_plfs_api_response(
            payload,
            indicator_code=indicator_code,
            year_type_code=year_type_code,
        )

        page_results.append(normalized)

        page_hashes.append(
            {
                "filename": path.name,
                "sha256": sha256_file(path),
                "page": normalized["pagination"]["page"],
            }
        )

    page_results.sort(
        key=lambda result: result["pagination"]["page"]
    )

    first_pagination = page_results[0]["pagination"]

    total_pages = first_pagination["total_pages"]
    total_records = first_pagination["total_records"]

    received_pages = [
        result["pagination"]["page"]
        for result in page_results
    ]

    expected_pages = list(range(1, total_pages + 1))

    if received_pages != expected_pages:
        raise ValueError(
            "Incomplete PLFS API download: "
            f"expected pages {expected_pages}, received {received_pages}"
        )

    for result in page_results:
        pagination = result["pagination"]

        if (
            pagination["total_pages"] != total_pages
            or pagination["total_records"] != total_records
        ):
            raise ValueError(
                "Inconsistent pagination metadata across API pages"
            )

    records = [
        record
        for result in page_results
        for record in result["records"]
    ]

    if len(records) != total_records:
        raise ValueError(
            f"Expected {total_records} records, received {len(records)}"
        )

    if not records:
        raise ValueError("PLFS API dataset contains no records")

    seen_hashes = set()

    for record in records:
        if record["row_hash"] in seen_hashes:
            raise ValueError(
                "Duplicate PLFS record detected across API pages"
            )

        seen_hashes.add(record["row_hash"])

    first_record = records[0]

    dataset_identity = {
        "indicator_code": indicator_code,
        "indicator_name": first_record["indicator_name"],
        "year_type_code": year_type_code,
        "year_type": first_record["year_type"],
        "year": first_record["year"],
        "frequency": first_record["frequency"],
    }

    for record in records:
        for field, expected in dataset_identity.items():
            if field == "year_type_code":
                continue
            if record[field] != expected:
                raise ValueError(
                    f"Mixed PLFS datasets detected: "
                    f"{field} does not match the first record"
                )

    dataset_key = (
        f"plfs-api-{indicator_code}-"
        f"{_safe_key(first_record['year_type'])}-"
        f"{_safe_key(first_record['year'])}"
    )

    page_hashes.sort(key=lambda item: item["page"])
    checksum = _manifest_checksum(page_hashes)

    existing_result = await db.execute(
        select(DataImportRun).where(
            DataImportRun.source_id == PLFS_SOURCE_ID,
            DataImportRun.dataset_key == dataset_key,
            DataImportRun.sha256 == checksum,
            DataImportRun.processing_version == processing_version,
            DataImportRun.import_status == "completed",
        )
    )

    existing = existing_result.scalar_one_or_none()

    if existing is not None:
        return existing

    source_result = await db.execute(
        select(DataSource).where(
            DataSource.id == PLFS_SOURCE_ID
        )
    )

    if source_result.scalar_one_or_none() is None:
        raise RuntimeError("PLFS source metadata is not registered")

    null_records = [
        {
            "row_hash": record["row_hash"],
            "state": record["state"],
            "gender": record["gender"],
            "sector": record["sector"],
            "age_group": record["age_group"],
            "weekly_status": record["weekly_status"],
            "religion": record["religion"],
            "social_group": record["social_group"],
            "general_education": record["general_education"],
        }
        for record in records
        if record["value"] is None
    ]
    null_value_count = len(null_records)
    numeric_value_count = len(records) - null_value_count
    null_value_percentage = round((null_value_count / len(records)) * 100.0, 4)
    validation_status = "Warning" if null_value_count else "Passed"
    quality_status = "warning" if null_value_count else "passed"

    quality = {
        "status": validation_status,
        "record_count": len(records),
        "normalized_records": len(records),
        "numeric_value_count": numeric_value_count,
        "null_value_count": null_value_count,
        "null_value_percentage": null_value_percentage,
        "invalid_records": 0,
        "rejected_records": 0,
        "pages_received": len(page_results),
        "pages_expected": total_pages,
        "duplicate_records": 0,
        "pagination_complete": True,
        "dataset_identity": dataset_identity,
        "notes": (
            [
                f"{null_value_count} source-provided null estimate(s) retained as SQL NULL without imputation."
            ]
            if null_value_count
            else []
        ),
        "null_records": null_records,
    }

    run = DataImportRun(
        source_id=PLFS_SOURCE_ID,
        dataset_key=dataset_key,
        original_filename=f"{dataset_key}.json",
        sha256=checksum,
        processing_version=processing_version,
        validation_status=validation_status,
        import_status="running",
        record_count=len(records),
        inserted_count=0,
        rejected_count=0,
        report={
            "quality": quality,
            "page_checksums": page_hashes,
        },
    )

    db.add(run)
    await db.flush()

    ingestion = DatasetIngestion(
        source_id=PLFS_SOURCE_ID,
        observation_start=None,
        observation_end=None,
        checksum_sha256=checksum,
        file_format="json",
        raw_uri=PLFS_API_URL,
        row_count=len(records),
        quality_status=quality_status,
        schema_snapshot={
            "dataset_key": dataset_key,
            "dataset_identity": dataset_identity,
            "source_fields": [
                "year_type",
                "year",
                "frequency",
                "indicator",
                "state",
                "gender",
                "sector",
                "AgeGroup",
                "weekly_status",
                "religion",
                "socialGroup",
                "General_Education",
                "value",
                "unit",
            ],
            "pagination": {
                "total_pages": total_pages,
                "total_records": total_records,
            },
            "page_checksums": page_hashes,
        },
        limitations={
            "data_basis": "Official MoSPI published aggregate API data",
            "microdata_loaded": False,
            "survey_weights_recalculated": False,
            "standard_errors_included": False,
            "source_values_preserved": True,
            "year_type_separation_required": True,
        },
    )

    db.add(ingestion)
    await db.flush()

    run.ingestion_id = ingestion.id

    estimates = [
        PLFSPublishedEstimate(
            ingestion_id=ingestion.id,
            indicator_code=record["indicator_code"],
            indicator_name=record["indicator_name"],
            year_type_code=year_type_code,
            year_type=record["year_type"],
            year=record["year"],
            frequency=record["frequency"],
            state=record["state"],
            gender=record["gender"],
            sector=record["sector"],
            age_group=record["age_group"],
            weekly_status=record["weekly_status"],
            religion=record["religion"],
            social_group=record["social_group"],
            general_education=record["general_education"],
            value=record["value"],
            unit=record["unit"],
            row_hash=record["row_hash"],
            raw_row=record["raw_row"],
        )
        for record in records
    ]

    db.add_all(estimates)
    await db.flush()

    run.inserted_count = len(estimates)
    run.import_status = "completed"
    run.completed_at = datetime.now(timezone.utc)
    run.report = {
        "dataset_key": dataset_key,
        "processing_version": processing_version,
        "record_count": len(records),
        "inserted_count": len(estimates),
        "rejected_count": 0,
        "quality": quality,
        "page_checksums": page_hashes,
        "microdata_loaded": False,
        "data_basis": "Official published aggregate API estimates",
    }

    await db.commit()

    return run
