"""Phase 5 self learning intelligence system

Revision ID: 004_self_learning
Revises: 003_phase3_upgrade
Create Date: 2026-06-24 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "004_self_learning"
down_revision = "003_phase3_upgrade"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(), nullable=True),
        sa.Column("prediction_type", sa.String(), nullable=False),
        sa.Column("prediction_text", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("calibrated_confidence", sa.Float(), nullable=True),
        sa.Column("predicted_by", sa.String(), nullable=False, server_default="Jarvis"),
        sa.Column("predicted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expected_resolution_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("actual_outcome", sa.Text(), nullable=True),
        sa.Column("accuracy_score", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["event_id"], ["market_events.event_id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_predictions_event", "predictions", ["event_id"])
    op.create_index("idx_predictions_resolution", "predictions", ["expected_resolution_date"])
    op.create_index("idx_predictions_resolved", "predictions", ["resolved"])
    op.create_index("idx_predictions_type", "predictions", ["prediction_type"])

    op.create_table(
        "prediction_outcomes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prediction_id", sa.Integer(), nullable=False),
        sa.Column("actual_outcome", sa.Text(), nullable=False),
        sa.Column("outcome_value", sa.Float(), nullable=True),
        sa.Column("accuracy_score", sa.Float(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["prediction_id"], ["predictions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_prediction_outcomes_prediction", "prediction_outcomes", ["prediction_id"])

    op.create_table(
        "agent_accuracy",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agent_name", sa.String(), nullable=False),
        sa.Column("prediction_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("success_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("success_rate", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("confidence_accuracy", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("reliability_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_name"),
    )
    op.create_index("idx_agent_accuracy_agent", "agent_accuracy", ["agent_name"])

    op.create_table(
        "forecast_accuracy",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("forecast_type", sa.String(), nullable=False),
        sa.Column("prediction_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("average_accuracy", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("brier_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("reliability_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("forecast_type"),
    )
    op.create_index("idx_forecast_accuracy_type", "forecast_accuracy", ["forecast_type"])

    op.create_table(
        "market_regimes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("regime_name", sa.String(), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("indicators", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_market_regimes_name", "market_regimes", ["regime_name"])
    op.create_index("idx_market_regimes_start", "market_regimes", ["start_date"])

    op.create_table(
        "watchtower_alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("alert_type", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("importance", sa.Float(), nullable=False),
        sa.Column("urgency", sa.Float(), nullable=False),
        sa.Column("impact_score", sa.Float(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("why_it_matters", sa.Text(), nullable=False),
        sa.Column("affected_entities", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("historical_context", sa.Text(), nullable=True),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default="false"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_watchtower_alert_type", "watchtower_alerts", ["alert_type"])
    op.create_index("idx_watchtower_subject", "watchtower_alerts", ["subject"])
    op.create_index("idx_watchtower_impact", "watchtower_alerts", ["impact_score"])

    op.create_table(
        "monitoring_watch_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_type", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False, server_default="70.0"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_monitoring_watch_items_type", "monitoring_watch_items", ["item_type"])
    op.create_index("idx_monitoring_watch_items_name", "monitoring_watch_items", ["name"])

    op.create_table(
        "research_missions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("mission_title", sa.String(), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="PENDING"),
        sa.Column("assigned_agents", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("tasks", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("evidence", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("final_report", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_research_missions_status", "research_missions", ["status"])

    op.create_table(
        "knowledge_objects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("object_type", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(), nullable=False),
        sa.Column("source_id", sa.String(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("superseded", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_knowledge_type", "knowledge_objects", ["object_type"])
    op.create_index("idx_knowledge_subject", "knowledge_objects", ["subject"])
    op.create_index("idx_knowledge_source", "knowledge_objects", ["source_id"])


def downgrade() -> None:
    op.drop_table("knowledge_objects")
    op.drop_table("research_missions")
    op.drop_table("monitoring_watch_items")
    op.drop_table("watchtower_alerts")
    op.drop_table("market_regimes")
    op.drop_table("forecast_accuracy")
    op.drop_table("agent_accuracy")
    op.drop_table("prediction_outcomes")
    op.drop_table("predictions")
