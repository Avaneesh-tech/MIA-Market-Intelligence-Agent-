from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from models.base import Base

class HistoricalOutcome(Base):
    __tablename__ = "historical_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, index=True, nullable=False)
    theme_name = Column(String, index=True, nullable=True)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    impact_direction = Column(String, nullable=False)  # POSITIVE, NEGATIVE
    impact_score = Column(Float, nullable=False)  # Actual measured impact
    outcome_strength = Column(String, nullable=False)  # STRONG, MODERATE, WEAK
    event_date = Column(DateTime(timezone=True), nullable=False, index=True)
    market_regime = Column(String, nullable=False)  # BULL, BEAR, RANGE_BOUND
    observation_date = Column(DateTime(timezone=True), nullable=False)  # When outcome was observed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    entity = relationship("Entity", foreign_keys=[entity_id])
