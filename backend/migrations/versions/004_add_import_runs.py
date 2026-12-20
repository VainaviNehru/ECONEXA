"""Add import-run lineage table.

Revision ID: 004_import_runs
Revises: 003_indexes
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "004_import_runs"
down_revision = "003_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "data_import_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ingestion_id", postgresql.UUID(as_uuid=True)),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_key", sa.String(100), nullable=False),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("processing_version", sa.String(50), nullable=False),
        sa.Column("validation_status", sa.String(20), nullable=False),
        sa.Column("import_status", sa.String(20), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("inserted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rejected_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("report", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["ingestion_id"], ["dataset_ingestions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_data_import_runs_source_dataset",
        "data_import_runs",
        ["source_id", "dataset_key"],
    )
    op.create_index(
        "ix_data_import_runs_sha256",
        "data_import_runs",
        ["sha256"],
    )


def downgrade() -> None:
    op.drop_index("ix_data_import_runs_sha256", table_name="data_import_runs")
    op.drop_index("ix_data_import_runs_source_dataset", table_name="data_import_runs")
    op.drop_table("data_import_runs")
