import hashlib
import json
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping


REQUIRED_FIELDS = (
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
)

SUPPORTED_INDICATORS = {1, 2, 3, 4, 6, 7, 8}
RATE_INDICATORS = {1, 2, 3}


def _row_hash(row: Mapping[str, Any], indicator_code: int) -> str:
    canonical_row = {
        key: (
            None
            if row[key] is None
            else str(row[key]).strip()
        )
        for key in REQUIRED_FIELDS
    }
    canonical = {
        "indicator_code": indicator_code,
        "row": canonical_row,
    }
    encoded = json.dumps(
        canonical,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def normalize_plfs_api_response(
    payload: Mapping[str, Any],
    indicator_code: int,
    year_type_code: int | None = None,
) -> dict[str, Any]:
    """Validate and normalize one paginated MoSPI PLFS API response."""

    if indicator_code not in SUPPORTED_INDICATORS:
        raise ValueError(f"Unsupported PLFS indicator code: {indicator_code}")

    if year_type_code is not None and year_type_code not in {1, 2}:
        raise ValueError("year_type_code must be 1 (agriculture) or 2 (calendar)")

    if payload.get("statusCode") is not True:
        raise ValueError(
            f"PLFS API request failed: {payload.get('msg', 'Unknown API error')}"
        )

    rows = payload.get("data")
    if not isinstance(rows, list):
        raise ValueError("PLFS API response 'data' must be a list")

    metadata = payload.get("meta_data")
    if not isinstance(metadata, dict):
        raise ValueError("PLFS API response is missing pagination metadata")

    required_metadata = ("page", "totalRecords", "totalPages", "recordPerPage")
    missing_metadata = [key for key in required_metadata if key not in metadata]
    if missing_metadata:
        raise ValueError(f"Missing pagination metadata: {missing_metadata}")

    page = int(metadata["page"])
    total_pages = int(metadata["totalPages"])
    total_records = int(metadata["totalRecords"])

    if page < 1 or total_pages < 1 or page > total_pages or total_records < 0:
        raise ValueError("Invalid PLFS pagination metadata")

    normalized_rows = []
    seen_hashes = set()

    for index, original in enumerate(rows):
        if not isinstance(original, dict):
            raise ValueError(f"Row {index} is not a JSON object")

        missing = [field for field in REQUIRED_FIELDS if field not in original]
        if missing:
            raise ValueError(f"Row {index} is missing fields: {missing}")

        raw_value = original["value"]
        row: dict[str, Any] = {}
        for field in REQUIRED_FIELDS:
            if field == "value" and raw_value is None:
                row[field] = None
            else:
                row[field] = (
                    str(original[field]).strip()
                    if original[field] is not None
                    else ""
                )

        empty_fields = [
            field
            for field, field_value in row.items()
            if field_value is not None and not field_value
        ]
        if empty_fields:
            raise ValueError(f"Row {index} has empty fields: {empty_fields}")

        if raw_value is None:
            value: Decimal | None = None
        else:
            try:
                value = Decimal(row["value"])
            except InvalidOperation as error:
                raise ValueError(
                    f"Row {index} has a non-numeric value: {row['value']!r}"
                ) from error

            if not value.is_finite():
                raise ValueError(f"Row {index} has a non-finite numeric value")

            if indicator_code in RATE_INDICATORS and not Decimal("0") <= value <= Decimal("100"):
                raise ValueError(
                    f"Row {index} rate value is outside [0, 100]: {value}"
                )

        if year_type_code == 1 and row["year_type"] != "Agriculture Year":
            raise ValueError(f"Row {index} does not match agricultural-year request")

        if year_type_code == 2 and row["year_type"] != "Calendar Year":
            raise ValueError(f"Row {index} does not match calendar-year request")

        digest = _row_hash(row, indicator_code)
        if digest in seen_hashes:
            raise ValueError(f"Duplicate PLFS record detected on page {page}")
        seen_hashes.add(digest)

        normalized_rows.append(
            {
                "indicator_code": indicator_code,
                "indicator_name": row["indicator"],
                "year_type": row["year_type"],
                "year": row["year"],
                "frequency": row["frequency"],
                "state": row["state"],
                "gender": row["gender"],
                "sector": row["sector"],
                "age_group": row["AgeGroup"],
                "weekly_status": row["weekly_status"],
                "religion": row["religion"],
                "social_group": row["socialGroup"],
                "general_education": row["General_Education"],
                "value": value,
                "unit": row["unit"],
                "row_hash": digest,
                "raw_row": dict(original),
            }
        )

    if len(rows) > int(metadata["recordPerPage"]):
        raise ValueError("Response contains more rows than the declared page size")

    return {
        "records": normalized_rows,
        "pagination": {
            "page": page,
            "total_pages": total_pages,
            "total_records": total_records,
            "records_in_page": len(normalized_rows),
        },
        "indicator_code": indicator_code,
        "year_type_code": year_type_code,
        "message": payload.get("msg"),
    }
