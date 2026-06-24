from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base

class Entity(Base):
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False, unique=True)
    entity_type = Column(String, nullable=False) # e.g., COMPANY, SECTOR, COMMODITY, INDEX
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class EntityRelationship(Base):
    __tablename__ = "entity_relationships"

    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    target_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    relationship_type = Column(String, nullable=False) 
    # e.g., SUPPLIER, CUSTOMER, COMPETITOR, SECTOR_MEMBER, INDEX_MEMBER, COMMODITY_EXPOSED
    relationship_strength = Column(Float, nullable=False, default=1.0)
    confidence_score = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class EventImpact(Base):
    __tablename__ = "event_impacts"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, ForeignKey("market_events.event_id"), nullable=False)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    
    impact_type = Column(String, nullable=False) # e.g., DIRECT, INDIRECT
    impact_level = Column(String, nullable=False) # e.g., CRITICAL, HIGH, RELEVANT, MONITOR, IGNORE
    impact_score = Column(Float, nullable=False, default=0.0)
    
    impact_order = Column(Integer, nullable=False, default=1)
    impact_mechanism = Column(String, nullable=True)
    relationship_path = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=False, default=1.0)
    
    nifty_exposure = Column(String, nullable=True)
    sensex_exposure = Column(String, nullable=True)
    banknifty_exposure = Column(String, nullable=True)
