"""Widen education geography fields for source names.

Revision ID: 005_education_geography
Revises: 004_import_runs
"""

from alembic import op
import sqlalchemy as sa


revision = "005_education_geography"
down_revision = "004_import_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "education_observations",
        sa.Column("geography_name", sa.String(length=255), nullable=True),
    )
    op.alter_column(
        "education_observations",
        "state_code",
        existing_type=sa.String(length=20),
        type_=sa.String(length=255),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "education_observations",
        "state_code",
        existing_type=sa.String(length=255),
        type_=sa.String(length=20),
        existing_nullable=True,
    )
    op.drop_column("education_observations", "geography_name")
