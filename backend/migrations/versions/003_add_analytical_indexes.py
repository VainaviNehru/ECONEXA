"""Add analytical query indexes.

Revision ID: 003_indexes
Revises: 002_sources
Create Date: 2026-12-20
"""

from alembic import op


revision = "003_indexes"
down_revision = "002_sources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_workforce_state_period",
        "workforce_observations",
        ["state_code", "period"],
    )
    op.create_index(
        "ix_workforce_sector_period",
        "workforce_observations",
        ["sector", "period"],
    )
    op.create_index(
        "ix_education_state_academic_year",
        "education_observations",
        ["state_code", "academic_year"],
    )
    op.create_index(
        "ix_skill_gap_state_period",
        "skill_gap_observations",
        ["state_code", "period"],
    )


def downgrade() -> None:
    op.drop_index("ix_skill_gap_state_period", table_name="skill_gap_observations")
    op.drop_index(
        "ix_education_state_academic_year",
        table_name="education_observations",
    )
    op.drop_index("ix_workforce_sector_period", table_name="workforce_observations")
    op.drop_index("ix_workforce_state_period", table_name="workforce_observations")
