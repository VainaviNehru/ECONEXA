import numpy as np
import pandas as pd

from app.data_science.statistics import correlation_matrix, descriptive_statistics
from app.ml.clustering import cluster_regions


WORKFORCE_INDICATORS = (
    "lfpr",
    "wpr",
    "unemployment_rate",
)

WORKFORCE_GROUP_DIMENSIONS = {
    "gender",
    "rural_urban",
    "age_group",
}


def workforce_outlier_summary(records: list[dict[str, object]]) -> dict[str, object]:
    values = pd.to_numeric(
        pd.Series([record.get("value") for record in records]),
        errors="coerce",
    ).replace([np.inf, -np.inf], np.nan)
    valid = values.dropna()
    result: dict[str, object] = {
        "method": "1.5 × IQR rule",
        "count": int(len(valid)),
        "available": len(valid) >= 4,
        "outlier_count": 0,
        "lower_bound": None,
        "upper_bound": None,
        "outliers": [],
        "interpretation": (
            "Flags are diagnostic only; no source observations are removed."
        ),
    }
    if len(valid) < 4:
        result["limitation"] = (
            "At least four valid geography-level estimates are required for an IQR screen."
        )
        return result

    q1 = float(valid.quantile(0.25))
    q3 = float(valid.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    outliers = []
    for record in records:
        value = record.get("value")
        if value is None or not np.isfinite(float(value)):
            continue
        numeric_value = float(value)
        if numeric_value < lower_bound or numeric_value > upper_bound:
            outliers.append(
                {
                    "geography": record.get("geography"),
                    "value": numeric_value,
                    "direction": "below" if numeric_value < lower_bound else "above",
                }
            )
    result.update(
        {
            "lower_bound": float(lower_bound),
            "upper_bound": float(upper_bound),
            "outlier_count": len(outliers),
            "outliers": outliers,
        }
    )
    return result


def compare_workforce_groups(
    records: list[dict[str, object]],
    *,
    dimension: str,
    first_group: str,
    second_group: str,
) -> dict[str, object]:
    if dimension not in WORKFORCE_GROUP_DIMENSIONS:
        raise ValueError(f"Unsupported comparison dimension: {dimension}")
    if first_group == second_group:
        raise ValueError("Comparison groups must be different")

    frame = pd.DataFrame.from_records(
        records,
        columns=[
            "geography_key",
            "geography",
            "group_value",
            "indicator_value",
        ],
    )
    first = frame.loc[
        frame["group_value"] == first_group,
        ["geography_key", "geography", "indicator_value"],
    ].rename(columns={"indicator_value": "first_value"})
    second = frame.loc[
        frame["group_value"] == second_group,
        ["geography_key", "geography", "indicator_value"],
    ].rename(columns={"indicator_value": "second_value"})
    if first["geography_key"].duplicated().any() or second[
        "geography_key"
    ].duplicated().any():
        raise ValueError("Duplicate geography observations prevent a valid match")

    comparison = first.merge(
        second,
        how="outer",
        on=["geography_key", "geography"],
        indicator=True,
        validate="one_to_one",
    )
    output_records: list[dict[str, object]] = []
    differences: list[float] = []
    missing_values = {"first_group": 0, "second_group": 0}
    unmatched_geographies = 0
    for row in comparison.to_dict(orient="records"):
        first_value = (
            float(row["first_value"])
            if pd.notna(row["first_value"])
            and np.isfinite(float(row["first_value"]))
            else None
        )
        second_value = (
            float(row["second_value"])
            if pd.notna(row["second_value"])
            and np.isfinite(float(row["second_value"]))
            else None
        )
        if row["_merge"] != "both":
            unmatched_geographies += 1
            status = "group_missing"
        elif first_value is None or second_value is None:
            status = "indicator_value_missing"
        else:
            status = "matched"
            differences.append(first_value - second_value)
        if first_value is None and row["_merge"] != "right_only":
            missing_values["first_group"] += 1
        if second_value is None and row["_merge"] != "left_only":
            missing_values["second_group"] += 1
        output_records.append(
            {
                "geography": row["geography"],
                "first_value": first_value,
                "second_value": second_value,
                "difference_percentage_points": (
                    first_value - second_value
                    if first_value is not None and second_value is not None
                    else None
                ),
                "status": status,
            }
        )

    return {
        "groups": {"first": first_group, "second": second_group},
        "matched_geographies": len(differences),
        "unmatched_geographies": unmatched_geographies,
        "missing_values": missing_values,
        "summary": descriptive_statistics(pd.Series(differences, dtype="float64")),
        "records": output_records,
        "interpretation": (
            f"A positive difference means {first_group} has a higher published "
            "indicator than "
            f"{second_group}; differences are percentage points."
        ),
        "inference_scope": "descriptive_source_published_geography_aggregates",
        "inferential_test": None,
    }


def workforce_indicator_correlations(
    records: list[dict[str, object]],
) -> dict[str, object]:
    frame = pd.DataFrame.from_records(
        records,
        columns=["geography_key", "geography", *WORKFORCE_INDICATORS],
    )
    if frame["geography_key"].duplicated().any():
        raise ValueError("Duplicate geography observations prevent correlation analysis")

    numeric = frame[list(WORKFORCE_INDICATORS)].apply(
        pd.to_numeric,
        errors="coerce",
    ).replace([np.inf, -np.inf], np.nan)
    complete = numeric.dropna()
    correlations: dict[str, object] = {}
    if len(complete) >= 2:
        for method in ("pearson", "spearman"):
            matrix = correlation_matrix(complete, method=method)
            correlations[method] = {
                row: {
                    column: (
                        value if np.isfinite(value) else None
                    )
                    for column, value in values.items()
                }
                for row, values in matrix.items()
            }
    else:
        correlations = {"pearson": None, "spearman": None}

    return {
        "geography_count": int(len(frame)),
        "complete_geographies": int(len(complete)),
        "missing_by_indicator": {
            column: int(numeric[column].isna().sum())
            for column in WORKFORCE_INDICATORS
        },
        "correlations": correlations,
        "inference_scope": "descriptive_state_or_ut_aggregate_associations",
        "limitations": [
            "Correlations are unweighted associations across published state/UT estimates, not individual-level relationships.",
            "LFPR, WPR and unemployment rate are definitionally related; correlations are not independent evidence or causal effects.",
            "Survey weights, strata, PSU values and design-adjusted uncertainty are unavailable.",
        ],
    }


def cluster_workforce_regions(
    records: list[dict[str, object]],
    *,
    cluster_count: int,
) -> dict[str, object]:
    frame = pd.DataFrame.from_records(
        records,
        columns=["geography_key", "geography", *WORKFORCE_INDICATORS],
    )
    if frame["geography_key"].duplicated().any():
        raise ValueError("Duplicate geography observations prevent clustering")
    frame = frame.dropna(subset=list(WORKFORCE_INDICATORS))
    if not np.isfinite(frame[list(WORKFORCE_INDICATORS)].to_numpy(dtype=float)).all():
        raise ValueError("Clustering indicators must be finite")
    if len(frame) < cluster_count + 1:
        raise ValueError(
            "Insufficient complete state/UT estimates for the selected cluster count"
        )

    result = cluster_regions(
        frame,
        feature_columns=list(WORKFORCE_INDICATORS),
        region_column="geography",
        cluster_count=cluster_count,
    )
    cluster_by_region = {
        assignment["region"]: assignment["cluster"]
        for assignment in result["assignments"]
    }
    assignments = [
        {
            "region": row["geography"],
            "cluster": cluster_by_region[row["geography"]],
            **{column: float(row[column]) for column in WORKFORCE_INDICATORS},
        }
        for row in frame.to_dict(orient="records")
    ]
    assignments_frame = pd.DataFrame.from_records(assignments)
    cluster_profiles = [
        {
            "cluster": int(cluster_id),
            "geography_count": int(len(group)),
            "mean_lfpr": float(group["lfpr"].mean()),
            "mean_wpr": float(group["wpr"].mean()),
            "mean_unemployment_rate": float(group["unemployment_rate"].mean()),
        }
        for cluster_id, group in assignments_frame.groupby("cluster", sort=True)
    ]
    result.update(
        {
            "complete_geographies": int(len(frame)),
            "features": list(WORKFORCE_INDICATORS),
            "cluster_profiles": cluster_profiles,
            "assignments": assignments,
            "inference_scope": "exploratory_2025_state_or_ut_similarity",
            "limitations": [
                "Clusters describe similarity among published 2025 state/UT rates; labels do not imply rank, quality or causality.",
                "LFPR, WPR and unemployment rate are definitionally related, and no survey-design adjustment is available.",
                "The selected cluster count is exploratory; cluster stability across periods cannot be assessed from this single-year dataset.",
            ],
        }
    )
    return result
