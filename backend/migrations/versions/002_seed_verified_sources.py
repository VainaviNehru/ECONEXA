"""Seed verified official source metadata.

Revision ID: 002_sources
Revises: 001_initial
Create Date: 2026-12-20
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "002_sources"
down_revision = "001_initial"
branch_labels = None
depends_on = None


sources = [
    (
        "d414a8ed-4a7f-4f0e-a4ec-2d6ad4efb0a8",
        "Periodic Labour Force Survey",
        "National Statistical Office, Ministry of Statistics and Programme Implementation",
        "https://microdata.gov.in/NADA/index.php/catalog/PLFS",
        "Annual and quarterly",
        "India",
        "Monthly/quarterly/annual",
        "candidate",
    ),
    (
        "8ad6c73e-5e14-45c1-bb5d-e2cd7db3ac61",
        "Census of India",
        "Office of the Registrar General and Census Commissioner",
        "https://censusindia.gov.in/census.website/",
        "Decennial",
        "India",
        "Decennial",
        "candidate",
    ),
    (
        "e2367e2c-773d-4d5d-926d-0bd798165a90",
        "All India Survey on Higher Education",
        "Ministry of Education",
        "https://aishe.gov.in/",
        "Academic year",
        "India",
        "Annual",
        "candidate",
    ),
    (
        "a9ae0b1a-bf5d-4a9d-a0bf-ae5e3cc9c1aa",
        "data.gov.in",
        "Government of India",
        "https://www.data.gov.in/",
        "Varies by resource",
        "India",
        "Varies by resource",
        "access_blocked",
    ),
    (
        "3b03ad1f-5ae6-448f-b0ff-2c47bdc7d5c4",
        "Ministry of Skill Development and Entrepreneurship",
        "Government of India",
        "https://www.msde.gov.in/",
        "Varies",
        "India",
        "Varies",
        "access_blocked",
    ),
]


def upgrade() -> None:
    for (
        source_id,
        name,
        publisher,
        source_url,
        publication_period,
        coverage,
        frequency,
        status,
    ) in sources:
        op.execute(
            sa.text(
                """
                INSERT INTO data_sources (
                    id, name, publisher, source_url, publication_period,
                    geographical_coverage, update_frequency, status, metadata_json
                )
                VALUES (
                    CAST(:source_id AS UUID), :name, :publisher, :source_url,
                    :publication_period, :coverage, :frequency, :status,
                    '{}'::jsonb
                )
                """
            ).bindparams(
                source_id=source_id,
                name=name,
                publisher=publisher,
                source_url=source_url,
                publication_period=publication_period,
                coverage=coverage,
                frequency=frequency,
                status=status,
            )
        )


def downgrade() -> None:
    op.execute(
        "DELETE FROM data_sources WHERE id IN ("
        "'d414a8ed-4a7f-4f0e-a4ec-2d6ad4efb0a8',"
        "'8ad6c73e-5e14-45c1-bb5d-e2cd7db3ac61',"
        "'e2367e2c-773d-4d5d-926d-0bd798165a90',"
        "'a9ae0b1a-bf5d-4a9d-a0bf-ae5e3cc9c1aa',"
        "'3b03ad1f-5ae6-448f-b0ff-2c47bdc7d5c4'"
        ")"
    )
