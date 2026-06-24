from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func
from models.base import Base

class Theme(Base):
    __tablename__ = "themes"

    theme_id = Column(String, primary_key=True, index=True)
    theme_name = Column(String, nullable=False, unique=True)
    status = Column(String, nullable=False) # EMERGING, ACTIVE, ACCELERATING, PEAKING, FADING
    first_seen = Column(DateTime(timezone=True), nullable=False)
    last_seen = Column(DateTime(timezone=True), nullable=False)
    days_active = Column(Integer, default=0)
    strength_score = Column(Float, default=0.0)
