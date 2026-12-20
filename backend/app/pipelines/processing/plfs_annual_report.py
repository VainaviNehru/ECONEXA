import re
from pathlib import Path
from typing import Mapping

import pandas as pd
import pdfplumber
from openpyxl import load_workbook


SOURCE_ID = "plfs-2025-annual-report"
METRIC_TABLES = {
    "16.0": ("participation_rate", "source_page_lfpr"),
    "17.0": ("employment_to_population_ratio", "source_page_wpr"),
    "18.0": ("unemployment_rate", "source_page_ur"),
}
TABLE_PAGE_NUMBERS = {
    "16.0": (142, 143, 144, 145),
    "17.0": (147, 148, 149, 150),
    "18.0": (152, 153, 154, 155),
}
AGE_GROUP_PATTERN = re.compile(r"(?im)^\s*age group\s*:\s*([^\r\n]+)")
TABLE_PATTERN = re.compile(r"Table\s*\(\s*(16\.0|17\.0|18\.0)\s*\)", re.IGNORECASE)
MISSING_VALUE_TOKENS = {"-", "--", "–", "—", "na", "n/a"}
OBSERVATION_KEY = (
    "geography_name",
    "age_group",
    "rural_urban",
    "gender",
    "period",
)
RATE_COLUMNS = (
    "participation_rate",
    "employment_to_population_ratio",
    "unemployment_rate",
)
VALUE_COLUMNS = (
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
RURAL_URBAN_GROUPS = ("rural", "urban", "all")
GENDER_GROUPS = ("male", "female", "person")
TABLE_ROW_VALUE_COUNT = len(RURAL_URBAN_GROUPS) * len(GENDER_GROUPS)


def _normalized_name(value: str) -> str:
    return " ".join(value.casefold().replace("&", " and ").replace(".", "").split())


def load_plfs_state_codes(path: Path) -> dict[str, tuple[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(path)

    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = next(
        (
            candidate
            for candidate in workbook.worksheets
            if candidate.max_row and candidate.max_column
        ),
        None,
    )
    if sheet is None:
        raise ValueError("PLFS state-code workbook has no worksheets")

    rows = sheet.iter_rows(values_only=True)
    headers = next(rows, None)
    if headers is None:
        raise ValueError("PLFS state-code workbook is empty")
    normalized_headers = [_normalized_name(str(value or "")) for value in headers]
    try:
        code_column = normalized_headers.index("state code")
        name_column = normalized_headers.index("state/ut name")
    except ValueError as error:
        raise ValueError(
            "PLFS state-code workbook must contain State Code and State/UT Name columns"
        ) from error

    state_codes: dict[str, tuple[str, str]] = {}
    for row in rows:
        code_value = row[code_column] if code_column < len(row) else None
        name_value = row[name_column] if name_column < len(row) else None
        if code_value is None or name_value is None:
            continue
        code = str(code_value).strip().zfill(2)
        name = " ".join(str(name_value).split())
        key = _normalized_name(name)
        if key in state_codes:
            raise ValueError(f"Duplicate PLFS state name in codebook: {name}")
        state_codes[key] = (code, name)
    if not state_codes:
        raise ValueError("PLFS state-code workbook contains no state records")
    return state_codes


def _geography(
    source_name: str,
    state_codes: Mapping[str, tuple[str, str]],
    *,
    page_number: int,
) -> tuple[str, str | None, str]:
    normalized = _normalized_name(source_name)
    if normalized == "all india":
        return "All India", None, "country"

    aliases = {
        "andaman and n island": "andaman and nicobar islands",
    }
    key = aliases.get(normalized, normalized)
    mapped = state_codes.get(key)
    if mapped is None:
        raise ValueError(
            f"Unmapped PLFS geography {source_name!r} on PDF page {page_number}"
        )
    state_code, state_name = mapped
    return state_name, state_code, "state_or_ut"


def _parse_numeric_row(line: str) -> tuple[str, list[float | None]] | None:
    tokens = line.split()
    if len(tokens) <= TABLE_ROW_VALUE_COUNT:
        return None

    raw_values = tokens[-TABLE_ROW_VALUE_COUNT:]
    values: list[float | None] = []
    for token in raw_values:
        if token.casefold() in MISSING_VALUE_TOKENS:
            values.append(None)
            continue
        try:
            values.append(float(token.replace(",", "")))
        except ValueError:
            return None

    geography_name = " ".join(tokens[:-TABLE_ROW_VALUE_COUNT]).strip()
    if not geography_name:
        return None
    return geography_name, values


def extract_plfs_annual_estimates(
    *,
    report_path: Path,
    state_codes: Mapping[str, tuple[str, str]],
    source_id: str = SOURCE_ID,
) -> pd.DataFrame:
    if not report_path.is_file():
        raise FileNotFoundError(report_path)

    observations: dict[tuple[str, str, str, str], dict[str, object]] = {}
    seen_table_rows: set[tuple[str, str, str]] = set()
    table_row_counts = {table_id: 0 for table_id in METRIC_TABLES}

    with pdfplumber.open(report_path) as pdf:
        for table_id, page_numbers in TABLE_PAGE_NUMBERS.items():
            metric_column, page_column = METRIC_TABLES[table_id]
            for page_number in page_numbers:
                if page_number > len(pdf.pages):
                    raise ValueError(
                        f"PLFS Table {table_id} expected on missing PDF page {page_number}"
                    )
                text = pdf.pages[page_number - 1].extract_text() or ""
                table_match = TABLE_PATTERN.search(text)
                if table_match is None or table_match.group(1) != table_id:
                    raise ValueError(
                        f"Expected PLFS Table {table_id} on PDF page {page_number}"
                    )
                age_match = AGE_GROUP_PATTERN.search(text)
                if age_match is None:
                    raise ValueError(
                        f"PLFS Table {table_id} has no age-group heading on PDF page {page_number}"
                    )
                age_group = " ".join(age_match.group(1).split())
                geography_rows: list[tuple[str, list[float | None]]] = []
                for line in text.splitlines():
                    parsed = _parse_numeric_row(line)
                    if parsed is not None:
                        geography_rows.append(parsed)

                if not geography_rows:
                    raise ValueError(
                        f"PLFS Table {table_id} has no geography rows on PDF page {page_number}"
                    )

                for source_geography, values in geography_rows:
                    geography_name, state_code, geography_level = _geography(
                        source_geography,
                        state_codes,
                        page_number=page_number,
                    )
                    table_key = (table_id, age_group, geography_name)
                    if table_key in seen_table_rows:
                        raise ValueError(
                            f"Duplicate PLFS table row for {geography_name}, "
                            f"age group {age_group}, Table {table_id}"
                        )
                    seen_table_rows.add(table_key)
                    table_row_counts[table_id] += 1

                    for index, value in enumerate(values):
                        rural_urban = RURAL_URBAN_GROUPS[index // len(GENDER_GROUPS)]
                        gender = GENDER_GROUPS[index % len(GENDER_GROUPS)]
                        key = (geography_name, age_group, rural_urban, gender)
                        record = observations.setdefault(
                            key,
                            {
                                "source_id": source_id,
                                "geography_name": geography_name,
                                "state_code": state_code,
                                "geography_level": geography_level,
                                "age_group": age_group,
                                "rural_urban": rural_urban,
                                "gender": gender,
                                "period": "2025",
                                "unit": "percent",
                            },
                        )
                        record[metric_column] = value
                        record[page_column] = page_number

    missing_tables = [
        table_id for table_id, row_count in table_row_counts.items() if row_count == 0
    ]
    if missing_tables:
        raise ValueError(f"Required PLFS report tables were not found: {missing_tables}")

    frame = pd.DataFrame.from_records(list(observations.values()))
    for column in VALUE_COLUMNS:
        if column not in frame.columns:
            frame[column] = None
    frame["reference_period"] = "January-December 2025"
    frame["source_id"] = source_id
    frame = frame[
        ["source_id", "reference_period", *VALUE_COLUMNS]
    ].sort_values(
        ["geography_level", "geography_name", "age_group", "rural_urban", "gender"],
        kind="stable",
    ).reset_index(drop=True)

    quality = validate_plfs_estimates(frame)
    if quality["status"] == "Failed":
        raise ValueError(f"PLFS annual report extraction failed validation: {quality}")
    return frame


def validate_plfs_estimates(frame: pd.DataFrame) -> dict[str, object]:
    missing_columns = [column for column in VALUE_COLUMNS if column not in frame.columns]
    if missing_columns:
        return {
            "status": "Failed",
            "row_count": len(frame),
            "duplicate_key_rows": 0,
            "missing_value_counts": {},
            "out_of_range_counts": {},
            "issues": [
                {
                    "severity": "Failed",
                    "code": "SCHEMA_MISSING_COLUMNS",
                    "message": f"Missing required columns: {', '.join(missing_columns)}",
                    "affected_rows": len(frame),
                }
            ],
        }

    duplicate_key_rows = int(frame.duplicated(subset=list(OBSERVATION_KEY), keep=False).sum())
    missing_value_counts = {
        column: int(frame[column].isna().sum()) for column in RATE_COLUMNS
    }
    out_of_range_counts: dict[str, int] = {}
    issues: list[dict[str, object]] = []

    for column in RATE_COLUMNS:
        values = pd.to_numeric(frame[column], errors="coerce")
        invalid_numeric = int((frame[column].notna() & values.isna()).sum())
        out_of_range = int(((values < 0) | (values > 100)).sum())
        out_of_range_counts[column] = out_of_range
        if invalid_numeric or out_of_range:
            issues.append(
                {
                    "severity": "Failed",
                    "code": "INVALID_PERCENTAGE",
                    "message": f"{column} contains non-numeric or out-of-range values",
                    "affected_rows": invalid_numeric + out_of_range,
                }
            )
        if missing_value_counts[column]:
            issues.append(
                {
                    "severity": "Warning",
                    "code": "MISSING_REPORTED_ESTIMATE",
                    "message": f"{column} contains missing values retained as missing",
                    "affected_rows": missing_value_counts[column],
                }
            )

    if duplicate_key_rows:
        issues.append(
            {
                "severity": "Failed",
                "code": "DUPLICATE_WORKFORCE_KEY",
                "message": "Duplicate geography, period, age, rural/urban and gender keys found",
                "affected_rows": duplicate_key_rows,
            }
        )

    status = (
        "Failed"
        if any(issue["severity"] == "Failed" for issue in issues)
        else "Warning"
        if issues
        else "Passed"
    )
    return {
        "status": status,
        "row_count": len(frame),
        "duplicate_key_rows": duplicate_key_rows,
        "missing_value_counts": missing_value_counts,
        "out_of_range_counts": out_of_range_counts,
        "issues": issues,
    }
