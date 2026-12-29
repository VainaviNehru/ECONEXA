from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = (
    "source_id",
    "reference_period",
    "geography_name",
    "geography_level",
    "age_group",
    "rural_urban",
    "gender",
    "period",
    "unit",
)
RATE_COLUMNS = (
    "participation_rate",
    "employment_to_population_ratio",
    "unemployment_rate",
)
OBSERVATION_KEY = (
    "geography_name",
    "age_group",
    "rural_urban",
    "gender",
    "period",
)
GENDER_ALIASES = {
    "m": "male",
    "male": "male",
    "f": "female",
    "female": "female",
    "p": "person",
    "person": "person",
    "persons": "person",
    "both": "person",
    "total": "person",
}
AREA_ALIASES = {
    "r": "rural",
    "rural": "rural",
    "u": "urban",
    "urban": "urban",
    "all": "all",
    "total": "all",
    "combined": "all",
    "rural+urban": "all",
}
METHODOLOGY_BREAK_YEARS = {
    2025: "MoSPI revamped the PLFS sampling methodology starting January 2025; do not pool pre-2025 and 2025+ estimates without documented harmonization.",
}


@dataclass(frozen=True)
class HistoricalValidationReport:
    status: str
    row_count: int
    duplicate_key_rows: int
    missing_value_counts: dict[str, int]
    out_of_range_counts: dict[str, int]
    periods: list[str]
    methodology_warnings: list[str]
    issues: list[dict[str, object]]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def read_historical_workforce_file(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, dtype={"state_code": "string"})
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype={"state_code": "string"})
    raise ValueError(f"Unsupported historical workforce file format: {suffix}")


def normalize_historical_workforce(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    cleaned.columns = [
        str(column).strip().lower().replace("-", "_").replace(" ", "_")
        for column in cleaned.columns
    ]
    for column in ("geography_name", "geography_level", "age_group", "period", "unit", "source_id"):
        if column in cleaned.columns:
            cleaned[column] = cleaned[column].astype("string").str.strip()
    if "gender" in cleaned.columns:
        cleaned["gender"] = (
            cleaned["gender"]
            .astype("string")
            .str.strip()
            .str.lower()
            .map(lambda value: GENDER_ALIASES.get(value, value) if pd.notna(value) else pd.NA)
        )
    if "rural_urban" in cleaned.columns:
        cleaned["rural_urban"] = (
            cleaned["rural_urban"]
            .astype("string")
            .str.strip()
            .str.lower()
            .map(lambda value: AREA_ALIASES.get(value, value) if pd.notna(value) else pd.NA)
        )
    if "age_group" in cleaned.columns:
        cleaned["age_group"] = cleaned["age_group"].astype("string").str.lower()
    for column in RATE_COLUMNS:
        if column in cleaned.columns:
            cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    return cleaned


def detect_methodology_breaks(periods: Iterable[str]) -> list[str]:
    years: set[int] = set()
    for period in periods:
        text = str(period).strip()
        if len(text) >= 4 and text[:4].isdigit():
            years.add(int(text[:4]))
    warnings: list[str] = []
    for break_year, message in sorted(METHODOLOGY_BREAK_YEARS.items()):
        if any(year < break_year for year in years) and any(year >= break_year for year in years):
            warnings.append(message)
    return warnings


def validate_historical_workforce(frame: pd.DataFrame) -> HistoricalValidationReport:
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing_columns:
        return HistoricalValidationReport(
            status="Failed",
            row_count=len(frame),
            duplicate_key_rows=0,
            missing_value_counts={},
            out_of_range_counts={},
            periods=[],
            methodology_warnings=[],
            issues=[
                {
                    "severity": "Failed",
                    "code": "SCHEMA_MISSING_COLUMNS",
                    "message": f"Missing required columns: {', '.join(missing_columns)}",
                    "affected_rows": len(frame),
                }
            ],
        )

    issues: list[dict[str, object]] = []
    duplicate_key_rows = int(frame.duplicated(subset=list(OBSERVATION_KEY), keep=False).sum())
    if duplicate_key_rows:
        issues.append(
            {
                "severity": "Failed",
                "code": "DUPLICATE_OBSERVATION_KEY",
                "message": "Duplicate geography, age_group, rural_urban, gender, and period keys found.",
                "affected_rows": duplicate_key_rows,
            }
        )

    missing_value_counts: dict[str, int] = {}
    out_of_range_counts: dict[str, int] = {}
    present_rates = [column for column in RATE_COLUMNS if column in frame.columns]
    for column in present_rates:
        numeric = pd.to_numeric(frame[column], errors="coerce")
        raw_arr = numeric.to_numpy(dtype=float, na_value=np.nan)
        non_finite = int((numeric.notna() & ~np.isfinite(raw_arr)).sum())
        missing_count = int(numeric.isna().sum())
        finite_numeric = numeric.where(np.isfinite(raw_arr))
        out_of_range = int(((finite_numeric < 0) | (finite_numeric > 100)).sum())
        missing_value_counts[column] = missing_count
        out_of_range_counts[column] = out_of_range + non_finite
        if non_finite:
            issues.append(
                {
                    "severity": "Failed",
                    "code": "RATE_NON_FINITE",
                    "message": f"{column} contains non-finite (inf/-inf) values.",
                    "affected_rows": non_finite,
                }
            )
        if out_of_range:
            issues.append(
                {
                    "severity": "Failed",
                    "code": "RATE_OUT_OF_RANGE",
                    "message": f"{column} contains values outside [0, 100].",
                    "affected_rows": out_of_range,
                }
            )
        if missing_count:
            issues.append(
                {
                    "severity": "Warning",
                    "code": "MISSING_RATE_RETAINED",
                    "message": f"{column} contains missing values retained without imputation.",
                    "affected_rows": missing_count,
                }
            )

    periods = sorted({str(value) for value in frame["period"].dropna().unique().tolist()})
    methodology_warnings = detect_methodology_breaks(periods)
    for warning in methodology_warnings:
        issues.append(
            {
                "severity": "Warning",
                "code": "METHODOLOGY_BREAK",
                "message": warning,
                "affected_rows": len(frame),
            }
        )

    status = (
        "Failed"
        if any(issue["severity"] == "Failed" for issue in issues)
        else "Warning"
        if issues
        else "Passed"
    )
    return HistoricalValidationReport(
        status=status,
        row_count=len(frame),
        duplicate_key_rows=duplicate_key_rows,
        missing_value_counts=missing_value_counts,
        out_of_range_counts=out_of_range_counts,
        periods=periods,
        methodology_warnings=methodology_warnings,
        issues=issues,
    )
