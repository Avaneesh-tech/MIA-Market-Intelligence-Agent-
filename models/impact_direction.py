from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from models.base import Base

class ImpactRelationship(Base):
    __tablename__ = "impact_relationships"

    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    target_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    relationship_type = Column(String, nullable=False)  # SUPPLIER, CUSTOMER, COMPETITOR, etc.
    impact_direction = Column(String, nullable=False)  # POSITIVE, NEGATIVE, INVERSE, DIRECT
    impact_strength = Column(Float, nullable=False, default=1.0)  # 0-1 scale
    confidence_score = Column(Float, nullable=False, default=0.7)
    reason = Column(Text, nullable=True)  # Why this direction holds
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    source_entity = relationship("Entity", foreign_keys=[source_entity_id])
    target_entity = relationship("Entity", foreign_keys=[target_entity_id])
