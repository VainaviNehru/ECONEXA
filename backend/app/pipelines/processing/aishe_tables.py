import json
import re
from pathlib import Path

import pandas as pd
import pdfplumber

from app.pipelines.processing.cleaning import (
    normalize_academic_year,
    normalize_nullable_decimal,
    normalize_state_name,
    normalize_whitespace,
)


YEAR_PATTERN = re.compile(r"^(?:19|20)\d{2}-\d{2}$")


def _category_mapping(mapping_path: Path) -> dict[str, str]:
    if not mapping_path.is_file():
        return {}
    with mapping_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def extract_aishe_gpi(
    *,
    source_id: str,
    report_path: Path,
    state_mapping_path: Path,
    category_mapping_path: Path,
) -> pd.DataFrame:
    records: list[dict] = []
    category_mapping = _category_mapping(category_mapping_path)

    with pdfplumber.open(report_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if "Table 48" not in text and "Gender Parity Index" not in text:
                continue

            lines = [normalize_whitespace(line) for line in text.splitlines()[:20]]
            category = None
            tables_for_category = page.extract_tables() or []
            for table in tables_for_category:
                if table and len(table) > 0 and len(table[0]) > 2:
                    header_category = normalize_whitespace(table[0][2])
                    if header_category in category_mapping:
                        category = category_mapping[header_category]
                        break
            if category is None:
                for line in lines:
                    if line in {"All", "ALL", "SC", "ST"}:
                        category = category_mapping.get(line, line)
                        break
            if category is None:
                continue

            tables = page.extract_tables() or []
            for table in tables:
                year_row_index = next(
                    (
                        index
                        for index, row in enumerate(table)
                        if sum(bool(YEAR_PATTERN.match(normalize_whitespace(cell) or "")) for cell in row) >= 4
                    ),
                    None,
                )
                if year_row_index is None:
                    continue

                year_row = table[year_row_index]
                years = [
                    normalize_academic_year(normalize_whitespace(cell))
                    for cell in year_row[2:]
                ]
                if len(years) < 4:
                    continue

                for row in table[year_row_index + 1 :]:
                    if len(row) < 3:
                        continue
                    state = normalize_state_name(row[1], state_mapping_path)
                    if state is None:
                        continue
                    if re.fullmatch(r"\d+", state):
                        continue

                    values = row[2 : 2 + len(years)]
                    for academic_year, raw_value in zip(years, values):
                        gpi = normalize_nullable_decimal(raw_value)
                        records.append(
                            {
                                "source_id": source_id,
                                "report_page": page_number,
                                "geography": state,
                                "geography_level": "country" if state == "All India" else "state_or_ut",
                                "category": category,
                                "academic_year": academic_year,
                                "gpi": gpi,
                                "indicator_status": "reported",
                            }
                        )

    frame = pd.DataFrame.from_records(records)
    if frame.empty:
        raise ValueError(f"No AISHE Table 48 observations extracted from {report_path}")
    return frame


def extract_aishe_ger(
    *,
    source_id: str,
    report_path: Path,
    state_mapping_path: Path,
) -> pd.DataFrame:
    records: list[dict] = []

    with pdfplumber.open(report_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if "Table 47" not in text and "Gross Enrollment Ratio" not in text:
                continue

            for table in page.extract_tables() or []:
                if len(table) < 5 or len(table[0]) < 11:
                    continue

                current_state = None
                for row in table:
                    if len(row) < 11:
                        continue
                    state_candidate = normalize_whitespace(row[1])
                    year = normalize_academic_year(state_candidate)

                    if state_candidate and not YEAR_PATTERN.match(state_candidate or ""):
                        if state_candidate not in {"ALL", "SC", "ST", "State/UTs"}:
                            current_state = normalize_state_name(
                                state_candidate,
                                state_mapping_path,
                            )
                            continue

                    if year is None or current_state is None:
                        continue

                    gender_columns = (
                        ("All", "Male", 2),
                        ("All", "Female", 3),
                        ("All", "Both", 4),
                        ("Scheduled Caste", "Male", 5),
                        ("Scheduled Caste", "Female", 6),
                        ("Scheduled Caste", "Both", 7),
                        ("Scheduled Tribe", "Male", 8),
                        ("Scheduled Tribe", "Female", 9),
                        ("Scheduled Tribe", "Both", 10),
                    )
                    for category, gender, column_index in gender_columns:
                        ger = normalize_nullable_decimal(row[column_index])
                        records.append(
                            {
                                "source_id": source_id,
                                "report_page": page_number,
                                "geography": current_state,
                                "geography_level": "country" if current_state == "All India" else "state_or_ut",
                                "category": category,
                                "gender": gender,
                                "academic_year": year,
                                "ger": ger,
                                "indicator_status": "reported",
                            }
                        )

    frame = pd.DataFrame.from_records(records)
    if frame.empty:
        raise ValueError(f"No AISHE Table 47 observations extracted from {report_path}")
    return frame
