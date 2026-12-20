"""Create ECONEXA initial analytical schema.

Revision ID: 001_initial
Revises:
Create Date: 2026-12-20
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("publication_period", sa.String(100)),
        sa.Column("geographical_coverage", sa.String(255)),
        sa.Column("update_frequency", sa.String(100)),
        sa.Column("license", sa.String(255)),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "dataset_ingestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("acquired_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("observation_start", sa.Date()),
        sa.Column("observation_end", sa.Date()),
        sa.Column("checksum_sha256", sa.String(64)),
        sa.Column("file_format", sa.String(50)),
        sa.Column("raw_uri", sa.Text()),
        sa.Column("row_count", sa.Integer()),
        sa.Column("quality_status", sa.String(50), nullable=False),
        sa.Column("schema_snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "geo_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("state_code", sa.String(20), nullable=False, unique=True),
        sa.Column("state_name", sa.String(255), nullable=False),
        sa.Column("region", sa.String(100)),
        sa.Column("boundary_year", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "geo_districts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("district_code", sa.String(30), nullable=False, unique=True),
        sa.Column("district_name", sa.String(255), nullable=False),
        sa.Column("state_code", sa.String(20), nullable=False),
        sa.Column("boundary_year", sa.Integer()),
        sa.ForeignKeyConstraint(["state_code"], ["geo_states.state_code"], ondelete="CASCADE"),
    )

    op.create_table(
        "quality_issues",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ingestion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("issue_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("column_name", sa.String(255)),
        sa.Column("affected_rows", sa.Integer()),
        sa.Column("details", postgresql.JSONB(), nullable=False),
        sa.Column("resolution", sa.Text()),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["ingestion_id"], ["dataset_ingestions.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "workforce_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ingestion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("geography_level", sa.String(20), nullable=False),
        sa.Column("state_code", sa.String(20)),
        sa.Column("district_code", sa.String(30)),
        sa.Column("rural_urban", sa.String(20)),
        sa.Column("gender", sa.String(20)),
        sa.Column("age_group", sa.String(50)),
        sa.Column("education_level", sa.String(100)),
        sa.Column("sector", sa.String(100)),
        sa.Column("period", sa.String(50), nullable=False),
        sa.Column("observation_date", sa.Date()),
        sa.Column("workforce_population", sa.Integer()),
        sa.Column("employed_count", sa.Integer()),
        sa.Column("unemployed_count", sa.Integer()),
        sa.Column("labour_force_count", sa.Integer()),
        sa.Column("participation_rate", sa.Numeric(8, 5)),
        sa.Column("unemployment_rate", sa.Numeric(8, 5)),
        sa.Column("employment_to_population_ratio", sa.Numeric(8, 5)),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column("source_notes", sa.Text()),
        sa.ForeignKeyConstraint(["ingestion_id"], ["dataset_ingestions.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "education_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ingestion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("geography_level", sa.String(20), nullable=False),
        sa.Column("state_code", sa.String(20)),
        sa.Column("district_code", sa.String(30)),
        sa.Column("institution_type", sa.String(100)),
        sa.Column("discipline", sa.String(150)),
        sa.Column("qualification_level", sa.String(100)),
        sa.Column("gender", sa.String(20)),
        sa.Column("academic_year", sa.String(20), nullable=False),
        sa.Column("student_count", sa.Integer()),
        sa.Column("institution_count", sa.Integer()),
        sa.Column("gross_enrolment_ratio", sa.Numeric(8, 5)),
        sa.Column("gender_parity_index", sa.Numeric(8, 5)),
        sa.Column("unit", sa.String(50), nullable=False),
        sa.Column("source_notes", sa.Text()),
        sa.ForeignKeyConstraint(["ingestion_id"], ["dataset_ingestions.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "skill_gap_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("geography_level", sa.String(20), nullable=False),
        sa.Column("state_code", sa.String(20)),
        sa.Column("sector", sa.String(100)),
        sa.Column("qualification_level", sa.String(100)),
        sa.Column("occupation", sa.String(150)),
        sa.Column("period", sa.String(50), nullable=False),
        sa.Column("indicator_type", sa.String(20), nullable=False),
        sa.Column("indicator_value", sa.Numeric(12, 6)),
        sa.Column("confidence_low", sa.Numeric(12, 6)),
        sa.Column("confidence_high", sa.Numeric(12, 6)),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column("source_ingestion_ids", postgresql.JSONB(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(), nullable=False),
        sa.CheckConstraint("indicator_type IN ('measured', 'estimated')"),
    )

    op.create_table(
        "statistical_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("result_type", sa.String(50), nullable=False),
        sa.Column("method", sa.String(100), nullable=False),
        sa.Column("period_start", sa.String(50)),
        sa.Column("period_end", sa.String(50)),
        sa.Column("parameters", postgresql.JSONB(), nullable=False),
        sa.Column("estimate", sa.Numeric(18, 10)),
        sa.Column("standard_error", sa.Numeric(18, 10)),
        sa.Column("p_value", sa.Numeric(18, 10)),
        sa.Column("confidence_low", sa.Numeric(18, 10)),
        sa.Column("confidence_high", sa.Numeric(18, 10)),
        sa.Column("details", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "forecast_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("model_name", sa.String(100), nullable=False),
        sa.Column("target_indicator", sa.String(100), nullable=False),
        sa.Column("geography_level", sa.String(20), nullable=False),
        sa.Column("geography_code", sa.String(30)),
        sa.Column("training_start", sa.String(50), nullable=False),
        sa.Column("training_end", sa.String(50), nullable=False),
        sa.Column("validation_method", sa.String(100), nullable=False),
        sa.Column("parameters", postgresql.JSONB(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(), nullable=False),
        sa.Column("limitations", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "forecast_points",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("forecast_period", sa.String(50), nullable=False),
        sa.Column("forecast_value", sa.Numeric(18, 10), nullable=False),
        sa.Column("confidence_low", sa.Numeric(18, 10)),
        sa.Column("confidence_high", sa.Numeric(18, 10)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["run_id"], ["forecast_runs.id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    for table in (
        "forecast_points",
        "forecast_runs",
        "statistical_results",
        "skill_gap_observations",
        "education_observations",
        "workforce_observations",
        "quality_issues",
        "geo_districts",
        "geo_states",
        "dataset_ingestions",
        "data_sources",
    ):
        op.drop_table(table)
