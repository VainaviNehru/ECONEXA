"""Preserve AISHE report edition on education observations.

Revision ID: 006_education_report_edition
Revises: 005_education_geography
"""

from alembic import op
import sqlalchemy as sa


revision = "006_education_report_edition"
down_revision = "005_education_geography"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "education_observations",
        sa.Column("source_edition", sa.String(length=50), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("education_observations", "source_edition")
