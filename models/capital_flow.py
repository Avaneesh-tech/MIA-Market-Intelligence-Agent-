from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func
from models.base import Base

class CapitalFlowSignal(Base):
    __tablename__ = "capital_flow_signals"

    id = Column(Integer, primary_key=True, index=True)
    flow_type = Column(String, nullable=False) # e.g., FII, DII, USDINR, BOND_YIELDS
    signal_direction = Column(String, nullable=False) # e.g., INFLOW, OUTFLOW, STABLE
    confidence = Column(Float, nullable=False, default=0.0)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
