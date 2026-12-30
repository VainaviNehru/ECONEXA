"""Allow NULL values in plfs_published_estimates.value.

Revision ID: 009_nullable_plfs_value
Revises: c7701126f1d6
"""

from alembic import op
import sqlalchemy as sa

revision = "009_nullable_plfs_value"
down_revision = "c7701126f1d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "plfs_published_estimates",
        "value",
        existing_type=sa.Numeric(precision=14, scale=5),
        nullable=True,
    )


def downgrade() -> None:
    null_count = op.get_bind().execute(
        sa.text("SELECT COUNT(*) FROM plfs_published_estimates WHERE value IS NULL")
    ).scalar_one()
    if null_count:
        raise RuntimeError(
            f"Cannot restore NOT NULL on plfs_published_estimates.value: "
            f"{null_count} row(s) contain NULL values. Remove or archive them manually before downgrading."
        )
    op.alter_column(
        "plfs_published_estimates",
        "value",
        existing_type=sa.Numeric(precision=14, scale=5),
        nullable=False,
    )
