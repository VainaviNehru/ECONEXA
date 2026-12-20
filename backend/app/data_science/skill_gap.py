import pandas as pd


VALID_INDICATOR_TYPES = {"measured", "estimated"}


def build_estimated_supply_proxy(
    frame: pd.DataFrame,
    *,
    geography_column: str,
    period_column: str,
    supply_count_column: str,
    employment_count_column: str,
) -> list[dict]:
    required = {
        geography_column,
        period_column,
        supply_count_column,
        employment_count_column,
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Required columns not found: {sorted(missing)}")

    records: list[dict] = []
    for (geography, period), group in frame.groupby(
        [geography_column, period_column],
        dropna=False,
    ):
        supply = group[supply_count_column].sum(min_count=1)
        employment = group[employment_count_column].sum(min_count=1)
        if pd.isna(supply) or pd.isna(employment) or employment == 0:
            continue

        records.append({
            "geography": str(geography),
            "period": str(period),
            "indicator_type": "estimated",
            "indicator_value": float(supply / employment),
            "method": "Supply-to-employment proxy; not a measured skill-demand gap",
            "limitations": [
                "Education supply is not equivalent to skill supply.",
                "Employment counts do not measure employer demand.",
                "The ratio requires compatible geography and period definitions.",
            ],
        })
    return records


def validate_measured_gap_record(record: dict) -> dict:
    indicator_type = record.get("indicator_type")
    if indicator_type not in VALID_INDICATOR_TYPES:
        raise ValueError("indicator_type must be 'measured' or 'estimated'")

    if indicator_type == "measured":
        required = {
            "source_ingestion_ids",
            "method",
            "period",
            "indicator_value",
        }
        missing = required.difference(record)
        if missing:
            raise ValueError(
                f"Measured gap record requires provenance fields: {sorted(missing)}"
            )
        if not record["source_ingestion_ids"]:
            raise ValueError("Measured gap record requires at least one source ingestion")

    return record
