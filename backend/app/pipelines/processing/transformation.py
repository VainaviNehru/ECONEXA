import pandas as pd


def calculate_gender_employment_gap(
    frame: pd.DataFrame,
    *,
    female_column: str,
    male_column: str,
    output_column: str = "gender_employment_gap",
) -> pd.DataFrame:
    if female_column not in frame.columns or male_column not in frame.columns:
        raise ValueError("Both female and male indicator columns are required")

    result = frame.copy()
    female = pd.to_numeric(result[female_column], errors="coerce")
    male = pd.to_numeric(result[male_column], errors="coerce")
    result[output_column] = female - male
    return result


def calculate_female_male_ratio(
    frame: pd.DataFrame,
    *,
    female_column: str,
    male_column: str,
    output_column: str = "female_male_ratio",
) -> pd.DataFrame:
    if female_column not in frame.columns or male_column not in frame.columns:
        raise ValueError("Both female and male indicator columns are required")

    result = frame.copy()
    female = pd.to_numeric(result[female_column], errors="coerce")
    male = pd.to_numeric(result[male_column], errors="coerce")
    result[output_column] = female.divide(male.where(male != 0))
    return result
