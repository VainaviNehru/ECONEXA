from dataclasses import asdict, dataclass
from typing import Iterable

import pandas as pd


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    code: str
    message: str
    affected_rows: int = 0


@dataclass(frozen=True)
class ValidationSummary:
    status: str
    issues: list[ValidationIssue]
    row_count: int
    duplicate_row_count: int

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "issues": [asdict(issue) for issue in self.issues],
            "row_count": self.row_count,
            "duplicate_row_count": self.duplicate_row_count,
        }


def validate_schema(frame: pd.DataFrame, required_columns: Iterable[str]) -> list[ValidationIssue]:
    missing = [column for column in required_columns if column not in frame.columns]
    if missing:
        return [
            ValidationIssue(
                severity="Failed",
                code="SCHEMA_MISSING_COLUMNS",
                message=f"Missing required columns: {', '.join(missing)}",
                affected_rows=len(frame),
            )
        ]
    return []


def validate_gpi(
    frame: pd.DataFrame,
    *,
    value_column: str = "gpi",
    duplicate_keys: tuple[str, ...] = (
        "source_id",
        "geography",
        "category",
        "academic_year",
    ),
) -> ValidationSummary:
    issues: list[ValidationIssue] = []
    duplicate_rows = int(frame.duplicated(subset=list(duplicate_keys), keep=False).sum())
    if duplicate_rows:
        issues.append(
            ValidationIssue(
                "Warning",
                "DUPLICATE_GPI_KEY",
                "Duplicate geography/category/year observations retained with source provenance.",
                duplicate_rows,
            )
        )

    if value_column not in frame.columns:
        issues.extend(validate_schema(frame, [value_column]))
    else:
        values = pd.to_numeric(frame[value_column], errors="coerce")
        negative = int((values < 0).sum())
        nonfinite = int((~values.isna() & ~values.apply(lambda value: pd.notna(value))).sum())
        if negative:
            issues.append(
                ValidationIssue(
                    "Failed",
                    "NEGATIVE_GPI",
                    "GPI values cannot be negative.",
                    negative,
                )
            )
        missing = int(values.isna().sum())
        over_10 = int((values > 10).sum())
        if over_10:
            issues.append(
                ValidationIssue(
                    "Warning",
                    "GPI_OUTLIER_OVER_10",
                    "GPI values above 10 require outlier review.",
                    over_10,
                )
            )
        if missing:
            issues.append(
                ValidationIssue(
                    "Warning",
                    "MISSING_GPI",
                    "Missing GPI values retained as missing.",
                    missing,
                )
            )

    if any(issue.severity == "Failed" for issue in issues):
        status = "Failed"
    elif issues:
        status = "Warning"
    else:
        status = "Passed"

    return ValidationSummary(
        status=status,
        issues=issues,
        row_count=len(frame),
        duplicate_row_count=duplicate_rows,
    )


def validate_ger(
    frame: pd.DataFrame,
    *,
    value_column: str = "ger",
    duplicate_keys: tuple[str, ...] = (
        "source_id",
        "geography",
        "category",
        "gender",
        "academic_year",
    ),
) -> ValidationSummary:
    issues: list[ValidationIssue] = []
    duplicate_rows = int(frame.duplicated(subset=list(duplicate_keys), keep=False).sum())
    if duplicate_rows:
        issues.append(
            ValidationIssue(
                "Warning",
                "DUPLICATE_GER_KEY",
                "Duplicate geography/category/gender/year observations retained with source provenance.",
                duplicate_rows,
            )
        )

    if value_column not in frame.columns:
        issues.extend(validate_schema(frame, [value_column]))
    else:
        values = pd.to_numeric(frame[value_column], errors="coerce")
        negative = int((values < 0).sum())
        over_100 = int((values > 100).sum())
        missing = int(values.isna().sum())
        if negative:
            issues.append(
                ValidationIssue(
                    "Failed",
                    "NEGATIVE_GER",
                    "GER values cannot be negative.",
                    negative,
                )
            )
        if over_100:
            issues.append(
                ValidationIssue(
                    "Warning",
                    "GER_OVER_100",
                    "GER values above 100 require denominator and extraction review.",
                    over_100,
                )
            )
        if missing:
            issues.append(
                ValidationIssue(
                    "Warning",
                    "MISSING_GER",
                    "Missing GER values retained as missing.",
                    missing,
                )
            )

    if any(issue.severity == "Failed" for issue in issues):
        status = "Failed"
    elif issues:
        status = "Warning"
    else:
        status = "Passed"

    return ValidationSummary(
        status=status,
        issues=issues,
        row_count=len(frame),
        duplicate_row_count=duplicate_rows,
    )
