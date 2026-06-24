from sqlalchemy import Column, Integer, String, Text, DateTime, Float
from sqlalchemy.sql import func
from models.base import Base

class MarketEvent(Base):
    __tablename__ = "market_events"

    event_id = Column(String, primary_key=True, index=True)
    document_id = Column(Integer, nullable=True) # Linking to raw_document
    event_type = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    source_url = Column(String, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
