"""Phase 5 extensions

Revision ID: 005_phase5_extensions
Revises: 004_self_learning
Create Date: 2026-06-24 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "005_phase5_extensions"
down_revision = "004_self_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create source_reliability table
    op.create_table(
        "source_reliability",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_name", sa.String(), nullable=False),
        sa.Column("signal_accuracy", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("prediction_accuracy", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("false_alarm_rate", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("average_lead_time", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("signal_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("prediction_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_name"),
    )
    op.create_index("idx_source_reliability_name", "source_reliability", ["source_name"])

    # Add columns to prediction_outcomes
    op.add_column("prediction_outcomes", sa.Column("resolution_method", sa.String(), nullable=True))
    op.add_column("prediction_outcomes", sa.Column("resolution_confidence", sa.Float(), nullable=True))
    op.add_column("prediction_outcomes", sa.Column("resolution_evidence", sa.Text(), nullable=True))


def downgrade() -> None:
    # Drop columns from prediction_outcomes
    op.drop_column("prediction_outcomes", "resolution_evidence")
    op.drop_column("prediction_outcomes", "resolution_confidence")
    op.drop_column("prediction_outcomes", "resolution_method")

    # Drop source_reliability table
    op.drop_table("source_reliability")
