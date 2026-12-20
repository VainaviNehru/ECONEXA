import argparse
import asyncio
from pathlib import Path

from app.db.session import SessionLocal, engine
from app.pipelines.loading.plfs import load_plfs_annual_estimates


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV = ROOT / "data" / "processed" / "plfs_2025_annual_estimates.csv"
DEFAULT_REPORT = ROOT / "data" / "raw" / "plfs_annual_report_2025.pdf"


async def run(csv_path: Path, report_path: Path) -> None:
    try:
        async with SessionLocal() as db:
            result = await load_plfs_annual_estimates(
                db,
                csv_path=csv_path,
                report_path=report_path,
            )
            print(
                {
                    "dataset_key": result.dataset_key,
                    "status": result.import_status,
                    "records": result.record_count,
                    "inserted_this_run": (
                        0
                        if result.report.get("rerun_result") == "already_imported"
                        else result.inserted_count
                    ),
                    "historical_inserted_count": result.inserted_count,
                    "rejected": result.rejected_count,
                    "rerun_result": result.report.get("rerun_result", "imported"),
                    "sha256": result.sha256,
                }
            )
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load official PLFS 2025 published estimates into PostgreSQL."
    )
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    asyncio.run(run(args.csv, args.report))


if __name__ == "__main__":
    main()
