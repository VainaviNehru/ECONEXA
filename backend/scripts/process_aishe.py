import json
from pathlib import Path

import pandas as pd

from app.pipelines.processing.aishe_tables import extract_aishe_gpi, extract_aishe_ger
from app.pipelines.processing.transformation import calculate_female_male_ratio
from app.pipelines.processing.validation import validate_gpi, validate_ger


BASE = Path(__file__).resolve().parents[2]
STATE_MAPPING = BASE / "data" / "metadata" / "state_name_mapping.json"
CATEGORY_MAPPING = BASE / "data" / "metadata" / "gpi_category_mapping.json"
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"
METADATA = BASE / "data" / "metadata"

REPORTS = [
    ("aishe-2023-24", RAW / "aishe_final_report_2023-24.pdf"),
    ("aishe-2022-23", RAW / "aishe_final_report_2022-23.pdf"),
]


def main() -> None:
    gpi_frames = []
    ger_frames = []

    for source_id, report_path in REPORTS:
        gpi_frames.append(
            extract_aishe_gpi(
                source_id=source_id,
                report_path=report_path,
                state_mapping_path=STATE_MAPPING,
                category_mapping_path=CATEGORY_MAPPING,
            )
        )
        ger_frames.append(
            extract_aishe_ger(
                source_id=source_id,
                report_path=report_path,
                state_mapping_path=STATE_MAPPING,
            )
        )

    gpi = pd.concat(gpi_frames, ignore_index=True)
    ger = pd.concat(ger_frames, ignore_index=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    METADATA.mkdir(parents=True, exist_ok=True)

    gpi.to_csv(PROCESSED / "aishe_gpi_long.csv", index=False)
    ger.to_csv(PROCESSED / "aishe_ger_long.csv", index=False)

    gpi_quality = validate_gpi(gpi).to_dict()
    ger_quality = validate_ger(ger).to_dict()
    (METADATA / "aishe_gpi_quality.json").write_text(
        json.dumps(gpi_quality, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (METADATA / "aishe_ger_quality.json").write_text(
        json.dumps(ger_quality, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    ger_pivot = ger.pivot_table(
        index=["source_id", "geography", "category", "academic_year"],
        columns="gender",
        values="ger",
        aggfunc="first",
    ).reset_index()
    ger_pivot = calculate_female_male_ratio(
        ger_pivot,
        female_column="Female",
        male_column="Male",
        output_column="female_male_ger_ratio",
    )
    ger_pivot.to_csv(PROCESSED / "aishe_ger_gender_ratio.csv", index=False)

    print(
        "GPI",
        len(gpi),
        gpi_quality["status"],
        "MISSING",
        int(gpi["gpi"].isna().sum()),
    )
    print(
        "GER",
        len(ger),
        ger_quality["status"],
        "MISSING",
        int(ger["ger"].isna().sum()),
        "OVER100",
        int((pd.to_numeric(ger["ger"], errors="coerce") > 100).sum()),
    )


if __name__ == "__main__":
    main()
