from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float
from sqlalchemy.sql import func
from models.base import Base

class RawDocument(Base):
    __tablename__ = "raw_documents"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    url = Column(String, unique=True, index=True, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String, unique=True, index=True, nullable=False)
    source_credibility = Column(Float, nullable=False, default=0.7)
    published_at = Column(DateTime(timezone=True), nullable=False)
    ingested_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_flag = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
