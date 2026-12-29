from pathlib import Path

import pandas as pd


def normalize_district_name(name: str | None) -> str:
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return ""
    cleaned = str(name).strip().casefold().replace("&", " and ").replace(".", "")
    return " ".join(cleaned.split())


def load_district_codebook(path: Path) -> dict[str, tuple[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    frame = pd.read_excel(path, dtype=str)
    normalized_cols = {
        " ".join(str(col).strip().casefold().split()): col for col in frame.columns
    }
    code_col = next(
        (normalized_cols[key] for key in normalized_cols if "district" in key and "code" in key),
        None,
    )
    name_col = next(
        (normalized_cols[key] for key in normalized_cols if "district" in key and "name" in key),
        None,
    )
    if code_col is None or name_col is None:
        raise ValueError("District codebook must contain district code and district name columns")

    mapping: dict[str, tuple[str, str]] = {}
    for _, row in frame.iterrows():
        raw_code = row[code_col]
        raw_name = row[name_col]
        if pd.isna(raw_code) or pd.isna(raw_name):
            continue
        code = str(raw_code).strip().zfill(3)
        name = " ".join(str(raw_name).split())
        key = normalize_district_name(name)
        if key:
            mapping[key] = (code, name)
    return mapping


def validate_district_observations(
    frame: pd.DataFrame,
    codebook: dict[str, tuple[str, str]],
    *,
    district_name_column: str = "district_name",
    boundary_year_column: str = "boundary_year",
    aliases: dict[str, str] | None = None,
) -> dict[str, object]:
    if district_name_column not in frame.columns:
        raise ValueError(f"District name column not found: {district_name_column}")

    normalized_aliases = {
        normalize_district_name(k): normalize_district_name(v)
        for k, v in (aliases or {}).items()
    }
    matched = 0
    unmatched: list[str] = []
    unique_names = list(frame[district_name_column].dropna().unique())
    for raw_name in unique_names:
        key = normalize_district_name(str(raw_name))
        canonical = normalized_aliases.get(key, key)
        if canonical in codebook:
            matched += 1
        else:
            unmatched.append(str(raw_name))

    total_unique = len(unique_names)
    boundary_years = (
        sorted({int(y) for y in pd.to_numeric(frame[boundary_year_column], errors="coerce").dropna().unique()})
        if boundary_year_column in frame.columns
        else []
    )
    status = "Warning" if unmatched else "Passed"
    return {
        "status": status,
        "row_count": int(len(frame)),
        "matched_districts": matched,
        "unmatched_districts": sorted(unmatched),
        "match_coverage_percent": round((matched / total_unique) * 100.0, 2) if total_unique else 0.0,
        "boundary_years": boundary_years,
    }
