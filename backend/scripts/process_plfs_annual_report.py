import argparse
import hashlib
import json
from pathlib import Path

import pdfplumber

from app.pipelines.processing.plfs_annual_report import (
    extract_plfs_annual_estimates,
    load_plfs_state_codes,
    validate_plfs_estimates,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORT = ROOT / "data" / "raw" / "plfs_annual_report_2025.pdf"
DEFAULT_STATE_CODES = (
    ROOT
    / "data"
    / "raw"
    / "plfs_2025_support"
    / "Indian_States_and_UTs_CodeName.xlsx"
)
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "plfs_2025_annual_estimates.csv"
DEFAULT_PROFILE = (
    ROOT / "data" / "metadata" / "plfs_2025_annual_report_profile.json"
)
REGISTRY_PATH = ROOT / "data" / "metadata" / "dataset_registry.json"
REPORT_SOURCE_ID = "plfs-2025-annual-report"
SUPPORT_SOURCE_IDS = {
    "plfs-2025-readme",
    "plfs-2025-data-layout",
    "plfs-2025-basic-strata",
    "plfs-2025-state-codes",
    "plfs-2025-district-codes",
}


def _update_registry(
    *,
    report_path: Path,
    output_path: Path,
    profile: dict[str, object],
) -> None:
    if not REGISTRY_PATH.is_file():
        raise FileNotFoundError(REGISTRY_PATH)
    records = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Dataset metadata registry must contain a JSON array")

    report_records = [
        record for record in records if record.get("source_id") == REPORT_SOURCE_ID
    ]
    if len(report_records) != 1:
        raise ValueError("Expected exactly one PLFS 2025 annual report registry entry")

    report_record = report_records[0]
    previous_ingestion = report_record.get("database_ingestion")
    current_processed_sha256 = profile["processed_sha256"]
    if previous_ingestion:
        if previous_ingestion.get("processed_sha256") == current_processed_sha256:
            processing_status = "extracted_profiled_postgres_loaded"
        else:
            previous_ingestion["status"] = "stale_processed_output"
            previous_ingestion["current_processed_sha256"] = current_processed_sha256
            processing_status = "extracted_profiled"
    else:
        processing_status = "extracted_profiled"

    report_record.update(
        {
            "status": "downloaded",
            "processing_status": processing_status,
            "raw_path": str(report_path),
            "processed_path": str(output_path),
            "processed_observations": profile["observation_count"],
            "processed_sha256": current_processed_sha256,
            "quality_status": profile["quality"]["status"],
            "publication_year": 2026,
            "source_tables": ["16.0", "17.0", "18.0"],
            "survey_design_status": (
                "Official published estimates; report microdata were not acquired"
            ),
        }
    )
    for record in records:
        if record.get("source_id") in SUPPORT_SOURCE_IDS:
            record["status"] = "downloaded"
            record["processing_status"] = "reference_metadata_inspected"

    REGISTRY_PATH.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def process_report(
    *,
    report_path: Path,
    state_codes_path: Path,
    output_path: Path,
    profile_path: Path,
) -> dict[str, object]:
    state_codes = load_plfs_state_codes(state_codes_path)
    frame = extract_plfs_annual_estimates(
        report_path=report_path,
        state_codes=state_codes,
    )
    quality = validate_plfs_estimates(frame)
    if quality["status"] == "Failed":
        raise ValueError(f"PLFS estimate validation failed: {quality}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False)
    digest = hashlib.sha256(report_path.read_bytes()).hexdigest()
    with pdfplumber.open(report_path) as report:
        page_count = len(report.pages)

    observed_geographies = set(
        frame.loc[
            frame["geography_level"] == "state_or_ut", "geography_name"
        ].dropna()
    )
    codebook_geographies = {
        state_name for _, state_name in state_codes.values()
    }
    profile = {
        "source_id": "plfs-2025-annual-report",
        "official_url": (
            "https://www.mospi.gov.in/uploads/publications_reports/"
            "publications_reports1780040415321_0624fb13-fb47-40bc-b470-"
            "7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf"
        ),
        "reference_period": "January-December 2025",
        "publication_date": "2026-03-27",
        "raw_path": str(report_path),
        "raw_bytes": report_path.stat().st_size,
        "sha256": digest,
        "page_count": page_count,
        "processed_path": str(output_path),
        "processed_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "observation_count": len(frame),
        "geography_count": int(frame["geography_name"].nunique()),
        "state_or_ut_count": int(
            frame.loc[frame["geography_level"] == "state_or_ut", "state_code"].nunique()
        ),
        "source_geographies_missing_from_published_tables": sorted(
            codebook_geographies - observed_geographies
        ),
        "age_groups": sorted(frame["age_group"].unique().tolist()),
        "rural_urban_groups": sorted(frame["rural_urban"].unique().tolist()),
        "gender_groups": sorted(frame["gender"].unique().tolist()),
        "metrics": {
            "participation_rate": "LFPR, Table 16.0",
            "employment_to_population_ratio": "WPR, Table 17.0",
            "unemployment_rate": "UR, Table 18.0",
        },
        "source_page_ranges": {
            column: [
                int(frame[column].min()),
                int(frame[column].max()),
            ]
            for column in (
                "source_page_lfpr",
                "source_page_wpr",
                "source_page_ur",
            )
        },
        "missing_values": {
            column: int(frame[column].isna().sum())
            for column in (
                "participation_rate",
                "employment_to_population_ratio",
                "unemployment_rate",
            )
        },
        "quality": quality,
        "limitations": [
            "These are source-reported aggregates, not unit-level PLFS observations.",
            "Published estimates are not recalculated or reweighted by ECONEXA.",
            "The state/UT table contains no Chandigarh row; no value was imputed.",
            "RSE tables and design-adjusted uncertainty are not included in this extract.",
            "PLFS microdata require the official NADA registration/login workflow.",
        ],
    }
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text(
        json.dumps(profile, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _update_registry(
        report_path=report_path,
        output_path=output_path,
        profile=profile,
    )
    return profile


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract source-reported PLFS 2025 annual state/UT estimates."
    )
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--state-codes", type=Path, default=DEFAULT_STATE_CODES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    args = parser.parse_args()
    profile = process_report(
        report_path=args.report,
        state_codes_path=args.state_codes,
        output_path=args.output,
        profile_path=args.profile,
    )
    print(
        json.dumps(
            {
                "status": profile["quality"]["status"],
                "observations": profile["observation_count"],
                "geographies": profile["geography_count"],
                "output": profile["processed_path"],
                "profile": str(args.profile),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
