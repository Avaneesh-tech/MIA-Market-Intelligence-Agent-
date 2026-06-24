from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from models.base import Base

class EntityAlias(Base):
    __tablename__ = "entity_aliases"

    id = Column(Integer, primary_key=True, index=True)
    alias_name = Column(String, index=True, nullable=False)
    canonical_entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False)
    alias_type = Column(String, nullable=False)  # COMMON_NAME, ABBREVIATION, ALTERNATIVE, TYPO
    confidence = Column(Float, nullable=False, default=0.8)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    canonical_entity = relationship("Entity", foreign_keys=[canonical_entity_id])

    __table_args__ = (
        # Composite index for faster lookups during canonicalization
        # ("idx_alias_canonical", "alias_name", "canonical_entity_id"),
    )
