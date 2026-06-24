from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base

class HistoricalEventPattern(Base):
    __tablename__ = "historical_event_patterns"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False, index=True)
    theme_name = Column(String, nullable=True)
    pattern_signature = Column(String, nullable=False, unique=True, index=True)
    occurrence_count = Column(Integer, nullable=False, default=1)
    avg_impact_score = Column(Float, nullable=False, default=0.0)
    success_rate = Column(Float, nullable=False, default=0.0)
    average_return = Column(Float, nullable=False, default=0.0)
    average_sector_performance = Column(Float, nullable=False, default=0.0)
    average_theme_performance = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.7)
    first_seen = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    occurrences = relationship("HistoricalEventOccurrence", back_populates="pattern")

class HistoricalEventOccurrence(Base):
    __tablename__ = "historical_event_occurrences"

    id = Column(Integer, primary_key=True, index=True)
    pattern_id = Column(Integer, ForeignKey("historical_event_patterns.id"), nullable=False)
    event_id = Column(String, ForeignKey("market_events.event_id"), nullable=False, unique=True)
    event_date = Column(DateTime(timezone=True), nullable=False)
    market_regime = Column(String, nullable=False)
    outcome_summary = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=False, default=1.0)
    
    pattern = relationship("HistoricalEventPattern", back_populates="occurrences")
