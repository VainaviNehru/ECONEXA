from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_DEMAND_COLUMNS = (
    "source_id",
    "period",
    "geography_name",
    "occupation_code",
    "occupation_title",
    "vacancy_count",
)
SKILL_SYNONYMS = {
    "py": "python",
    "python3": "python",
    "sql server": "sql",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "powerbi": "power bi",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",
}


def normalize_skill_name(skill: str) -> str:
    cleaned = " ".join(str(skill).strip().lower().split())
    return SKILL_SYNONYMS.get(cleaned, cleaned)


def parse_and_normalize_skills(raw_skills: str | None) -> list[str]:
    if raw_skills is None or (isinstance(raw_skills, float) and pd.isna(raw_skills)):
        return []
    tokens = [token.strip() for token in str(raw_skills).replace(";", ",").split(",")]
    normalized = sorted({normalize_skill_name(token) for token in tokens if token})
    return normalized


def read_employer_demand_file(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported employer demand file format: {suffix}")


def validate_employer_demand(frame: pd.DataFrame) -> dict[str, object]:
    missing = [column for column in REQUIRED_DEMAND_COLUMNS if column not in frame.columns]
    if missing:
        return {
            "status": "Failed",
            "row_count": int(len(frame)),
            "issues": [f"Missing required columns: {', '.join(missing)}"],
        }
    vacancies = pd.to_numeric(frame["vacancy_count"], errors="coerce")
    vac_arr = vacancies.to_numpy(dtype=float, na_value=np.nan)
    non_finite = int((vacancies.notna() & ~np.isfinite(vac_arr)).sum())
    finite_vac = vacancies.where(np.isfinite(vac_arr))
    negative = int((finite_vac < 0).sum())
    missing_vacancies = int(vacancies.isna().sum())
    issues: list[str] = []
    if non_finite:
        issues.append(f"vacancy_count contains {non_finite} non-finite value(s)")
    if negative:
        issues.append(f"vacancy_count contains {negative} negative value(s)")
    if missing_vacancies:
        issues.append(f"vacancy_count contains {missing_vacancies} missing value(s)")
    status = "Failed" if (negative or non_finite) else "Warning" if issues else "Passed"
    return {
        "status": status,
        "row_count": int(len(frame)),
        "total_vacancies": float(finite_vac.dropna().sum()),
        "unique_occupations": int(frame["occupation_code"].nunique(dropna=True)),
        "issues": issues,
    }


def compute_supply_demand_gap(
    supply: pd.DataFrame,
    demand: pd.DataFrame,
    *,
    join_keys: tuple[str, ...] = ("geography_name", "period", "occupation_code"),
) -> list[dict[str, object]]:
    for key in (*join_keys, "qualified_supply_count"):
        if key not in supply.columns:
            raise ValueError(f"Supply column missing: {key}")
    for key in (*join_keys, "vacancy_count"):
        if key not in demand.columns:
            raise ValueError(f"Demand column missing: {key}")

    s_agg = supply.groupby(list(join_keys), as_index=False)["qualified_supply_count"].sum()
    d_agg = demand.groupby(list(join_keys), as_index=False)["vacancy_count"].sum()
    merged = s_agg.merge(d_agg, on=list(join_keys), how="inner")
    results: list[dict[str, object]] = []
    for row in merged.to_dict(orient="records"):
        supply_val = float(row["qualified_supply_count"])
        demand_val = float(row["vacancy_count"])
        gap = supply_val - demand_val
        results.append(
            {
                **{key: row[key] for key in join_keys},
                "indicator_type": "measured",
                "qualified_supply_count": supply_val,
                "vacancy_count": demand_val,
                "gap_supply_minus_demand": gap,
                "status": "surplus" if gap > 0 else "shortage" if gap < 0 else "balanced",
            }
        )
    return results
