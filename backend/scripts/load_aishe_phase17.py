import asyncio
from pathlib import Path

from app.db.session import SessionLocal
from app.pipelines.loading.postgres import load_aishe_education_table


BASE = Path(__file__).resolve().parents[2]
PROCESSED = BASE / "data" / "processed"


async def main() -> None:
    jobs = [
        (
            "aishe-gpi",
            PROCESSED / "aishe_gpi_long.csv",
            "aishe_gpi_long.csv",
        ),
        (
            "aishe-ger",
            PROCESSED / "aishe_ger_long.csv",
            "aishe_ger_long.csv",
        ),
    ]
    async with SessionLocal() as db:
        for dataset_key, csv_path, original_filename in jobs:
            run = await load_aishe_education_table(
                db,
                csv_path=csv_path,
                dataset_key=dataset_key,
                original_filename=original_filename,
                processing_version="phase16-v1",
            )
            print(
                dataset_key,
                run.import_status,
                run.inserted_count,
                run.rejected_count,
                run.report,
            )


if __name__ == "__main__":
    asyncio.run(main())
