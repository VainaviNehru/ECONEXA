from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import pandas as pd


REQUIRED_DESIGN_FIELDS = ("mult", "mfsu", "bstrm", "strm", "sstrm", "sss")


@dataclass(frozen=True)
class FixedWidthField:
    name: str
    start: int  # 1-indexed inclusive
    length: int
    dtype: str = "string"


def _validate_layout(layout: list[FixedWidthField]) -> None:
    if not layout:
        raise ValueError("Layout must contain at least one field definition")
    ordered = sorted(layout, key=lambda field: field.start)
    prev_end = 0
    seen_names: set[str] = set()
    for field in ordered:
        if field.start < 1 or field.length < 1:
            raise ValueError(f"Invalid field position/length for {field.name!r}")
        if field.name in seen_names:
            raise ValueError(f"Duplicate field name in layout: {field.name!r}")
        if field.start <= prev_end:
            raise ValueError(f"Overlapping fixed-width field definition for {field.name!r}")
        seen_names.add(field.name)
        prev_end = field.start + field.length - 1


def parse_fixed_width_file(
    path: Path,
    layout: list[FixedWidthField],
    *,
    strict_length: bool = False,
) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    _validate_layout(layout)
    min_length = max(field.start + field.length - 1 for field in layout)

    records: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            line = raw_line.rstrip("\r\n")
            if not line:
                continue
            if strict_length and len(line) < min_length:
                raise ValueError(
                    f"Truncated record at line {line_number}: length {len(line)} < required {min_length}"
                )
            record: dict[str, object] = {"source_line": line_number}
            for field in layout:
                raw_value = line[field.start - 1 : field.start - 1 + field.length].strip()
                if raw_value == "":
                    record[field.name] = None
                elif field.dtype == "float":
                    record[field.name] = float(raw_value)
                elif field.dtype == "int":
                    record[field.name] = int(raw_value)
                else:
                    record[field.name] = raw_value
            records.append(record)
    return pd.DataFrame.from_records(records)


def apply_plfs_multiplier(
    frame: pd.DataFrame,
    *,
    multiplier_column: str = "mult",
    divisor: float = 100.0,
    output_column: str = "final_weight",
) -> pd.DataFrame:
    if multiplier_column not in frame.columns:
        raise ValueError(f"Multiplier column not found: {multiplier_column}")
    if divisor <= 0:
        raise ValueError("divisor must be positive")
    result = frame.copy()
    numeric = pd.to_numeric(result[multiplier_column], errors="coerce")
    if (numeric < 0).any():
        raise ValueError("Survey multiplier cannot contain negative values")
    result[output_column] = numeric / divisor
    return result


def validate_and_join_household_person(
    households: pd.DataFrame,
    persons: pd.DataFrame,
    *,
    join_keys: tuple[str, ...] = ("fsu", "ssu"),
    person_key_column: str = "person_id",
) -> tuple[pd.DataFrame, dict[str, object]]:
    for key in join_keys:
        if key not in households.columns:
            raise ValueError(f"Household join key missing: {key}")
        if key not in persons.columns:
            raise ValueError(f"Person join key missing: {key}")

    hh_duplicates = int(households.duplicated(subset=list(join_keys), keep=False).sum())
    person_key_cols = [*join_keys, person_key_column] if person_key_column in persons.columns else list(join_keys)
    person_duplicates = int(persons.duplicated(subset=person_key_cols, keep=False).sum())
    if hh_duplicates:
        raise ValueError(f"Duplicate household keys detected: {hh_duplicates}")
    if person_duplicates and person_key_column in persons.columns:
        raise ValueError(f"Duplicate person keys detected: {person_duplicates}")

    merged = persons.merge(
        households,
        on=list(join_keys),
        how="left",
        indicator=True,
        suffixes=("", "_hh"),
        validate="many_to_one",
    )
    unmatched_persons = int((merged["_merge"] != "both").sum())
    merged = merged.drop(columns=["_merge"])
    report: dict[str, object] = {
        "household_rows": int(len(households)),
        "person_rows": int(len(persons)),
        "joined_rows": int(len(merged)),
        "unmatched_person_rows": unmatched_persons,
        "design_fields_present": [
            field for field in REQUIRED_DESIGN_FIELDS if field in merged.columns
        ],
        "design_fields_missing": [
            field for field in REQUIRED_DESIGN_FIELDS if field not in merged.columns
        ],
    }
    return merged, report


def plfs_microdata_access_status() -> Mapping[str, object]:
    return {
        "available_locally": False,
        "catalog_id": "284",
        "catalog_url": "https://microdata.gov.in/NADA/index.php/catalog/284",
        "required_files": ["CHHV1.txt", "CPERV1.txt"],
        "access_requirement": "Official MoSPI NADA account registration and Get Microdata approval",
        "status": "BLOCKED",
    }
