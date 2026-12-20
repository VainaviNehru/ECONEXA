"""Add PLFS published-estimate geography labels and source metadata.

Revision ID: 007_plfs_estimates
Revises: 006_education_report_edition
"""

import json

from alembic import op
import sqlalchemy as sa


revision = "007_plfs_estimates"
down_revision = "006_education_report_edition"
branch_labels = None
depends_on = None


PLFS_SOURCE_ID = "d414a8ed-4a7f-4f0e-a4ec-2d6ad4efb0a8"
PLFS_METADATA = {
    "published_aggregate_report": {
        "title": "Annual Report Periodic Labour Force Survey (PLFS 2025)",
        "official_url": (
            "https://www.mospi.gov.in/uploads/publications_reports/"
            "publications_reports1780040415321_0624fb13-fb47-40bc-b470-"
            "7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf"
        ),
        "publication_date": "2026-03-27",
        "reference_period": "January-December 2025",
        "indicators": ["LFPR", "WPR", "unemployment rate"],
        "geography": "35 published state/UT estimates plus All India",
        "estimation_basis": "Official source-reported estimates; not recalculated by ECONEXA",
        "licence_restrictions": "Public report; microdata access subject to NADA registration and terms",
    },
    "unit_level_microdata": {
        "catalog_id": "284",
        "catalog_url": "https://microdata.gov.in/NADA/index.php/catalog/284",
        "access_status": "Official NADA account registration and login required",
        "locally_acquired": False,
        "catalog_case_counts": {
            "CHHV1.txt": 270472,
            "CPERV1.txt": 1148634,
        },
        "sampling_design": "Stratified multistage rotational panel; two-year frame rotation; four monthly visits",
        "weight_variable": "mult; README2025 defines final weight as MULT/100",
        "strata_variables": ["bstrm", "strm", "sstrm", "sss"],
        "primary_sampling_unit_variable": "mfsu",
        "household_identifier": "ssu",
        "design_variance_fields": ["zst", "nsc", "caph", "smallh"],
        "fields_verified_in": "Official DDI metadata and PLFS 2025 README/layout documents",
    },
}


def upgrade() -> None:
    op.add_column(
        "workforce_observations",
        sa.Column("geography_name", sa.String(length=255), nullable=True),
    )
    result = op.get_bind().execute(
        sa.text(
            """
            UPDATE data_sources
            SET status = 'published_aggregate_available',
                publication_period = 'January-December 2025',
                geographical_coverage = '35 published state/UT estimates plus All India',
                update_frequency = 'Annual; monthly and quarterly bulletins',
                metadata_json = COALESCE(metadata_json, '{}'::jsonb) || CAST(:metadata AS jsonb)
            WHERE id = CAST(:source_id AS UUID)
            """
        ),
        {
            "source_id": PLFS_SOURCE_ID,
            "metadata": json.dumps(PLFS_METADATA),
        },
    )
    if result.rowcount != 1:
        raise RuntimeError("The seeded PLFS data source was not found")


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE data_sources
            SET status = 'candidate',
                publication_period = 'Annual and quarterly',
                geographical_coverage = 'India',
                update_frequency = 'Monthly/quarterly/annual',
                metadata_json = COALESCE(metadata_json, '{}'::jsonb)
                    - 'published_aggregate_report'
                    - 'unit_level_microdata'
            WHERE id = CAST(:source_id AS UUID)
            """
        ).bindparams(source_id=PLFS_SOURCE_ID)
    )
    op.drop_column("workforce_observations", "geography_name")
