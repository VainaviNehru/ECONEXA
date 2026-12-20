from dataclasses import asdict, dataclass

import pandas as pd


@dataclass(frozen=True)
class QualityReport:
    row_count: int
    column_count: int
    duplicate_row_count: int
    duplicate_key_count: dict[str, int]
    missing_value_counts: dict[str, int]
    missing_value_percentages: dict[str, float]
    detected_dtypes: dict[str, str]

    def to_dict(self) -> dict:
        return asdict(self)


def assess_quality(
    frame: pd.DataFrame,
    *,
    duplicate_keys: tuple[str, ...] = (),
) -> QualityReport:
    missing_counts = frame.isna().sum()
    missing_percentages = (
        missing_counts.astype(float).div(len(frame)).mul(100).fillna(0)
        if len(frame)
        else missing_counts.astype(float)
    )

    duplicate_key_counts: dict[str, int] = {}
    for key in duplicate_keys:
        if key not in frame.columns:
            raise ValueError(f"Duplicate key column not found: {key}")
        duplicate_key_counts[key] = int(frame.duplicated(subset=[key], keep=False).sum())

    return QualityReport(
        row_count=len(frame),
        column_count=len(frame.columns),
        duplicate_row_count=int(frame.duplicated().sum()),
        duplicate_key_count=duplicate_key_counts,
        missing_value_counts={str(k): int(v) for k, v in missing_counts.items()},
        missing_value_percentages={
            str(k): round(float(v), 6) for k, v in missing_percentages.items()
        },
        detected_dtypes={str(k): str(v) for k, v in frame.dtypes.items()},
    )
