from sqlalchemy.orm import Session
from models.event import MarketEvent
from models.entity import EventImpact, Entity, EntityRelationship
from models.theme import Theme
from models.pattern import HistoricalEventPattern, HistoricalEventOccurrence
from core.database import SessionLocal
from core.logger import logger
import hashlib
from datetime import datetime, timezone

class HistoricalPatternEngine:
    def process_high_impact_events(self):
        logger.info("Starting Historical Pattern Engine")
        db: Session = SessionLocal()
        try:
            # Find recent events with a max impact score > 70
            # For simplicity, we just query events that don't have occurrences logged yet
            # In production, we'd join and filter properly.
            recent_events = db.query(MarketEvent).filter(
                ~MarketEvent.event_id.in_(db.query(HistoricalEventOccurrence.event_id))
            ).all()

            for event in recent_events:
                # Check highest impact score
                highest_impact = db.query(EventImpact).filter(EventImpact.event_id == event.event_id).order_by(EventImpact.impact_score.desc()).first()
                if highest_impact and highest_impact.impact_score > 70:
                    self._process_event(db, event, highest_impact.impact_score)
                    
            db.commit()
            logger.info("Historical Pattern Engine completed")
        except Exception as e:
            db.rollback()
            logger.error("Error in Historical Pattern Engine", error=str(e))
        finally:
            db.close()

    def _process_event(self, db: Session, event: MarketEvent, max_impact_score: float):
        signature = self.generate_pattern_signature(db, event)
        pattern = db.query(HistoricalEventPattern).filter(HistoricalEventPattern.pattern_signature == signature).first()
        
        # Get active theme (proxy for market regime)
        top_theme = db.query(Theme).filter(Theme.status.in_(["ACTIVE", "ACCELERATING"])).order_by(Theme.strength_score.desc()).first()
        market_regime = top_theme.theme_name if top_theme else "Neutral Market"

        if not pattern:
            # Create new pattern
            pattern = HistoricalEventPattern(
                event_type=event.event_type,
                theme_name=market_regime,
                pattern_signature=signature,
                occurrence_count=1,
                avg_impact_score=max_impact_score,
                success_rate=0.0,
                first_seen=event.timestamp,
                last_seen=event.timestamp
            )
            db.add(pattern)
            db.flush()
        else:
            # Update existing pattern
            pattern.occurrence_count += 1
            pattern.avg_impact_score = ((pattern.avg_impact_score * (pattern.occurrence_count - 1)) + max_impact_score) / pattern.occurrence_count
            pattern.last_seen = event.timestamp
            db.add(pattern)

        # Log Occurrence
        occurrence = HistoricalEventOccurrence(
            pattern_id=pattern.id,
            event_id=event.event_id,
            event_date=event.timestamp,
            market_regime=market_regime,
            outcome_summary="Impacts propagating through graph...", # This would ideally look back 3 months later
            confidence_score=0.9
        )
        db.add(occurrence)
        logger.info(f"Logged historical occurrence for event {event.event_id} under pattern {pattern.id}")

    def generate_pattern_signature(self, db: Session, event: MarketEvent) -> str:
        # We build a deterministic string: EVENT_TYPE + Top 2 Direct Sector/Commodity Exposures
        direct_impacts = db.query(EventImpact).filter(
            EventImpact.event_id == event.event_id, 
            EventImpact.impact_order == 1
        ).all()
        
        entity_ids = [imp.entity_id for imp in direct_impacts]
        
        # Find sectors/commodities connected to these direct entities
        exposures = db.query(EntityRelationship.target_entity_id).filter(
            EntityRelationship.source_entity_id.in_(entity_ids),
            EntityRelationship.relationship_type.in_(["SECTOR_MEMBER", "COMMODITY_EXPOSED"])
        ).distinct().all()
        
        exposure_ids = [e[0] for e in exposures]
        exposure_entities = db.query(Entity).filter(Entity.id.in_(exposure_ids)).order_by(Entity.name).all()
        
        exposure_names = [e.name for e in exposure_entities[:2]] # Take top 2 for generalized signature
        
        sig_string = f"{event.event_type}::" + "::".join(exposure_names)
        return hashlib.sha256(sig_string.encode('utf-8')).hexdigest()

    def find_similar_events(self, db: Session, event_id: str) -> dict:
        event = db.query(MarketEvent).filter(MarketEvent.event_id == event_id).first()
        if not event:
            return {}

        signature = self.generate_pattern_signature(db, event)
        pattern = db.query(HistoricalEventPattern).filter(HistoricalEventPattern.pattern_signature == signature).first()
        
        if not pattern:
            return {
                "similar_events": [],
                "historical_outcomes": [],
                "pattern_confidence": 0.0,
                "historical_reliability": 0.0
            }

        # Similar occurrences excluding current event
        occurrences = db.query(HistoricalEventOccurrence).filter(
            HistoricalEventOccurrence.pattern_id == pattern.id,
            HistoricalEventOccurrence.event_id != event.event_id
        ).all()

        similar_events = []
        outcomes = []
        for occ in occurrences:
            e = db.query(MarketEvent).filter(MarketEvent.event_id == occ.event_id).first()
            if e:
                similar_events.append({"event_id": e.event_id, "title": e.title, "date": e.timestamp})
                if occ.outcome_summary:
                    outcomes.append(occ.outcome_summary)

        # Calculate a naive similarity/reliability score based on occurrences
        reliability = min(100.0, (pattern.occurrence_count * 20.0))

        return {
            "pattern_id": pattern.id,
            "similar_events": similar_events,
            "historical_outcomes": outcomes,
            "pattern_confidence": min(100.0, reliability + 10.0),
            "historical_reliability": reliability
        }

    def calculate_similarity_score(self, event1: MarketEvent, event2: MarketEvent) -> float:
        # Dynamic comparison between two events if they don't share exact pattern hash
        if event1.event_type == event2.event_type:
            return 80.0
        return 20.0
