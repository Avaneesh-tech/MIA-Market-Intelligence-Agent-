from models.event import MarketEvent
from models.entity import EventImpact
from core.logger import logger
from sqlalchemy.orm import Session
from core.database import SessionLocal

class ImpactScoringEngine:
    def process_impacts(self):
        logger.info("Starting Impact Scoring Engine")
        db: Session = SessionLocal()
        try:
            # Re-score all impacts that might need it (stubbed to look at new impacts)
            impacts = db.query(EventImpact).filter(EventImpact.impact_score == 0.0).all()
            for impact in impacts:
                impact.impact_score = self.calculate_score(impact)
                impact.impact_level = self.calculate_level(impact.impact_score)
            db.commit()
            logger.info("Impact Scoring Engine completed")
        except Exception as e:
            db.rollback()
            logger.error("Error in Impact Scoring Engine", error=str(e))
        finally:
            db.close()

    def calculate_score(self, impact: EventImpact) -> float:
        # We will use proxy heuristics for market_cap, index, sector, etc since we don't have real live data
        # In a real system, these would fetch from the entity's fundamental data table.
        market_cap_weight = 20.0 if impact.impact_order == 1 else 10.0
        index_exposure = 15.0 if impact.nifty_exposure else 5.0
        sector_exposure = 10.0
        # For simplicity, extract relationship strength if it was stored or just proxy it
        # Actually relationship strength and confidence are passed from the graph engine
        relationship_strength_score = 20.0 * (1.0 / impact.impact_order) # Decays with order
        commodity_sensitivity = 10.0
        confidence_weight = 25.0 * impact.confidence_score
        
        score = market_cap_weight + index_exposure + sector_exposure + relationship_strength_score + commodity_sensitivity + confidence_weight
        return min(100.0, score)

    def calculate_level(self, score: float) -> str:
        if score > 85: return "CRITICAL"
        if score > 70: return "HIGH"
        if score > 50: return "RELEVANT"
        if score > 25: return "MONITOR"
        return "IGNORE"
