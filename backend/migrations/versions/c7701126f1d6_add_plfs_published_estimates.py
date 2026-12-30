"""add PLFS published estimates

Revision ID: c7701126f1d6
Revises: 007_plfs_estimates
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c7701126f1d6"
down_revision = "007_plfs_estimates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plfs_published_estimates",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ingestion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("indicator_code", sa.Integer(), nullable=False),
        sa.Column("indicator_name", sa.String(length=255), nullable=False),
        sa.Column("year_type_code", sa.Integer(), nullable=True),
        sa.Column("year_type", sa.String(length=50), nullable=False),
        sa.Column("year", sa.String(length=30), nullable=False),
        sa.Column("frequency", sa.String(length=30), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("gender", sa.String(length=30), nullable=False),
        sa.Column("sector", sa.String(length=50), nullable=False),
        sa.Column("age_group", sa.String(length=100), nullable=False),
        sa.Column("weekly_status", sa.String(length=50), nullable=False),
        sa.Column("religion", sa.String(length=100), nullable=False),
        sa.Column("social_group", sa.String(length=100), nullable=False),
        sa.Column("general_education", sa.String(length=150), nullable=False),
        sa.Column("value", sa.Numeric(precision=14, scale=5), nullable=False),
        sa.Column("unit", sa.String(length=30), nullable=False),
        sa.Column("row_hash", sa.String(length=64), nullable=False),
        sa.Column("raw_row", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_id"],
            ["dataset_ingestions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "ingestion_id",
            "row_hash",
            name="uq_plfs_estimate_ingestion_row_hash",
        ),
    )

    op.create_index(
        "ix_plfs_estimate_indicator_year",
        "plfs_published_estimates",
        ["indicator_code", "year"],
        unique=False,
    )
    op.create_index(
        "ix_plfs_estimate_state_year",
        "plfs_published_estimates",
        ["state", "year"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_plfs_estimate_state_year",
        table_name="plfs_published_estimates",
    )
    op.drop_index(
        "ix_plfs_estimate_indicator_year",
        table_name="plfs_published_estimates",
    )
    op.drop_table("plfs_published_estimates")
