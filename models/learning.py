from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from models.base import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, ForeignKey("market_events.event_id"), nullable=True, index=True)
    prediction_type = Column(String, nullable=False, index=True)
    prediction_text = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    calibrated_confidence = Column(Float, nullable=True)
    predicted_by = Column(String, nullable=False, default="Jarvis")
    predicted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expected_resolution_date = Column(DateTime(timezone=True), nullable=False, index=True)
    resolved = Column(Boolean, nullable=False, default=False, index=True)
    actual_outcome = Column(Text, nullable=True)
    accuracy_score = Column(Float, nullable=True)


class PredictionOutcome(Base):
    __tablename__ = "prediction_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id"), nullable=False, index=True)
    actual_outcome = Column(Text, nullable=False)
    outcome_value = Column(Float, nullable=True)
    accuracy_score = Column(Float, nullable=False)
    evidence = Column(Text, nullable=True)
    resolution_method = Column(String, nullable=True)
    resolution_confidence = Column(Float, nullable=True)
    resolution_evidence = Column(Text, nullable=True)  # JSON-serialized list of strings
    resolved_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)



class AgentAccuracy(Base):
    __tablename__ = "agent_accuracy"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, nullable=False, unique=True, index=True)
    prediction_count = Column(Integer, nullable=False, default=0)
    success_count = Column(Integer, nullable=False, default=0)
    success_rate = Column(Float, nullable=False, default=0.0)
    confidence_accuracy = Column(Float, nullable=False, default=0.0)
    reliability_score = Column(Float, nullable=False, default=0.5)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ForecastAccuracy(Base):
    __tablename__ = "forecast_accuracy"

    id = Column(Integer, primary_key=True, index=True)
    forecast_type = Column(String, nullable=False, unique=True, index=True)
    prediction_count = Column(Integer, nullable=False, default=0)
    average_accuracy = Column(Float, nullable=False, default=0.0)
    brier_score = Column(Float, nullable=False, default=0.0)
    reliability_score = Column(Float, nullable=False, default=0.5)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class MarketRegime(Base):
    __tablename__ = "market_regimes"

    id = Column(Integer, primary_key=True, index=True)
    regime_name = Column(String, nullable=False, index=True)
    start_date = Column(DateTime(timezone=True), nullable=False, index=True)
    end_date = Column(DateTime(timezone=True), nullable=True)
    confidence = Column(Float, nullable=False, default=0.0)
    indicators = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class WatchtowerAlert(Base):
    __tablename__ = "watchtower_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String, nullable=False, index=True)
    subject = Column(String, nullable=False, index=True)
    importance = Column(Float, nullable=False)
    urgency = Column(Float, nullable=False)
    impact_score = Column(Float, nullable=False, index=True)
    message = Column(Text, nullable=False)
    why_it_matters = Column(Text, nullable=False)
    affected_entities = Column(Text, nullable=False, default="[]")
    historical_context = Column(Text, nullable=True)
    recommended_action = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    acknowledged = Column(Boolean, nullable=False, default=False)


class MonitoringWatchItem(Base):
    __tablename__ = "monitoring_watch_items"

    id = Column(Integer, primary_key=True, index=True)
    item_type = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False, index=True)
    threshold = Column(Float, nullable=False, default=70.0)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ResearchMission(Base):
    __tablename__ = "research_missions"

    id = Column(Integer, primary_key=True, index=True)
    mission_title = Column(String, nullable=False)
    objective = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="PENDING", index=True)
    assigned_agents = Column(Text, nullable=False, default="[]")
    tasks = Column(Text, nullable=False, default="[]")
    evidence = Column(Text, nullable=False, default="[]")
    final_report = Column(Text, nullable=True)
    confidence = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class KnowledgeObject(Base):
    __tablename__ = "knowledge_objects"

    id = Column(Integer, primary_key=True, index=True)
    object_type = Column(String, nullable=False, index=True)
    subject = Column(String, nullable=False, index=True)
    content = Column(Text, nullable=False)
    source_type = Column(String, nullable=False)
    source_id = Column(String, nullable=True, index=True)
    confidence = Column(Float, nullable=False, default=0.5)
    version = Column(Integer, nullable=False, default=1)
    superseded = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class SourceReliability(Base):
    __tablename__ = "source_reliability"

    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String, nullable=False, unique=True, index=True)
    signal_accuracy = Column(Float, nullable=False, default=0.0)
    prediction_accuracy = Column(Float, nullable=False, default=0.0)
    false_alarm_rate = Column(Float, nullable=False, default=0.0)
    average_lead_time = Column(Float, nullable=False, default=0.0)  # in hours
    signal_count = Column(Integer, nullable=False, default=0)
    prediction_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

