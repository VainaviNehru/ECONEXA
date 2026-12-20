import pandas as pd
import json
from pathlib import Path


def normalize_column_names(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    cleaned.columns = [
        str(column).strip().lower().replace("-", "_").replace(" ", "_")
        for column in cleaned.columns
    ]
    return cleaned


def trim_string_columns(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    for column in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[column] = cleaned[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )
    return cleaned


def normalize_whitespace(value):
    if value is None:
        return None
    if not isinstance(value, str):
        return value
    normalized = " ".join(value.replace("\n", " ").split())
    return normalized or None


def normalize_nullable_decimal(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    normalized = normalize_whitespace(value)
    if normalized is None:
        return None
    if normalized.lower() in {"-", "--", "—", "na", "n/a", "not available", "nil"}:
        return None
    normalized = normalized.replace(",", "")
    try:
        return float(normalized)
    except ValueError:
        return None


def normalize_academic_year(value):
    normalized = normalize_whitespace(value)
    if normalized is None:
        return None
    if len(normalized) >= 7 and normalized[4] in "/-":
        return normalized[:7].replace("/", "-")
    return normalized


def normalize_state_name(value, mapping_path: Path):
    normalized = normalize_whitespace(value)
    if normalized is None:
        return None
    if mapping_path.is_file():
        with mapping_path.open("r", encoding="utf-8") as file:
            mapping = json.load(file)
    else:
        mapping = {}
    return mapping.get(normalized, normalized)
