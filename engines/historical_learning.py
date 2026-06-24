from sqlalchemy.orm import Session
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from models.event import MarketEvent
from models.pattern import HistoricalEventPattern, HistoricalEventOccurrence
from models.historical_outcome import HistoricalOutcome
from models.entity import Entity
from core.logger import logger
import json

class HistoricalLearningEngine:
    """
    Converts historical memory into a learning system.
    Finds similar past events and predicts outcomes based on history.
    """
    
    # Similarity weights
    SIMILARITY_WEIGHTS = {
        "event_type": 0.25,
        "sector_overlap": 0.20,
        "commodity_overlap": 0.20,
        "theme_overlap": 0.15,
        "capital_flow_overlap": 0.10,
        "market_regime": 0.10
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def find_similar_events(self, event: Dict, limit: int = 50) -> List[Dict]:
        """
        Find similar historical events based on multiple factors.
        
        event: {
            "event_type": str,
            "theme": str,
            "entities": [str],
            "sectors": [str],
            "commodities": [str],
            "capital_flows": [str],
            "market_regime": str
        }
        
        Returns list of similar events with similarity scores.
        """
        patterns = self.db.query(HistoricalEventPattern).filter(
            HistoricalEventPattern.event_type == event.get("event_type")
        ).all()
        
        similar_events = []
        
        for pattern in patterns:
            similarity_score = self.calculate_similarity_score(event, pattern)
            
            if similarity_score > 0.5:  # Only return events with >50% similarity
                # Get occurrences for this pattern
                occurrences = self.db.query(HistoricalEventOccurrence).filter(
                    HistoricalEventOccurrence.pattern_id == pattern.id
                ).order_by(HistoricalEventOccurrence.event_date.desc()).limit(limit).all()
                
                similar_events.append({
                    "pattern_id": pattern.id,
                    "event_type": pattern.event_type,
                    "theme": pattern.theme_name,
                    "similarity_score": similarity_score,
                    "occurrence_count": pattern.occurrence_count,
                    "success_rate": pattern.success_rate,
                    "average_return": pattern.average_return,
                    "confidence_score": pattern.confidence_score,
                    "occurrences": [
                        {
                            "event_id": occ.event_id,
                            "event_date": occ.event_date.isoformat(),
                            "market_regime": occ.market_regime,
                            "outcome_summary": occ.outcome_summary
                        }
                        for occ in occurrences
                    ]
                })
        
        return sorted(similar_events, key=lambda x: x["similarity_score"], reverse=True)
    
    def calculate_similarity_score(self, current_event: Dict, 
                                   historical_pattern: HistoricalEventPattern) -> float:
        """
        Calculate similarity between current event and historical pattern.
        Uses weighted combination of similarity factors.
        """
        score = 0.0
        
        # Event type match (already filtered in find_similar_events)
        if current_event.get("event_type") == historical_pattern.event_type:
            score += 0.25
        
        # Sector overlap
        sector_overlap = self._calculate_overlap(
            current_event.get("sectors", []),
            historical_pattern.theme_name or ""
        )
        score += sector_overlap * self.SIMILARITY_WEIGHTS["sector_overlap"]
        
        # Commodity overlap (if applicable)
        commodity_overlap = self._calculate_overlap(
            current_event.get("commodities", []),
            historical_pattern.theme_name or ""
        )
        score += commodity_overlap * self.SIMILARITY_WEIGHTS["commodity_overlap"]
        
        # Theme overlap
        theme_overlap = 1.0 if current_event.get("theme") == historical_pattern.theme_name else 0.0
        score += theme_overlap * self.SIMILARITY_WEIGHTS["theme_overlap"]
        
        # Capital flow overlap
        capital_flow_overlap = self._calculate_overlap(
            current_event.get("capital_flows", []),
            historical_pattern.theme_name or ""
        )
        score += capital_flow_overlap * self.SIMILARITY_WEIGHTS["capital_flow_overlap"]
        
        # Market regime (if current regime is known)
        if current_event.get("market_regime"):
            # Check if historical occurrences had same regime
            same_regime_count = 0
            occurrences = self.db.query(HistoricalEventOccurrence).filter(
                HistoricalEventOccurrence.pattern_id == historical_pattern.id,
                HistoricalEventOccurrence.market_regime == current_event.get("market_regime")
            ).count()
            
            total_occurrences = self.db.query(HistoricalEventOccurrence).filter(
                HistoricalEventOccurrence.pattern_id == historical_pattern.id
            ).count()
            
            if total_occurrences > 0:
                regime_overlap = occurrences / total_occurrences
                score += regime_overlap * self.SIMILARITY_WEIGHTS["market_regime"]
        
        return min(score, 1.0)  # Cap at 1.0
    
    def calculate_historical_reliability(self, pattern_id: int) -> float:
        """
        Calculate how reliable a historical pattern is based on:
        - Success rate
        - Occurrence frequency
        - Consistency
        """
        pattern = self.db.query(HistoricalEventPattern).filter(
            HistoricalEventPattern.id == pattern_id
        ).first()
        
        if not pattern:
            return 0.0
        
        # Success rate is the primary indicator
        base_reliability = pattern.success_rate
        
        # Increase confidence if pattern occurs frequently
        occurrence_boost = min(pattern.occurrence_count / 10, 0.2)  # Up to 20% boost
        
        # Consistency check - low variance in outcomes
        outcomes = self.db.query(HistoricalOutcome).filter(
            HistoricalOutcome.event_type == pattern.event_type
        ).all()
        
        if outcomes:
            # Check variance in impact scores
            impact_scores = [o.impact_score for o in outcomes]
            variance = sum((x - sum(impact_scores) / len(impact_scores)) ** 2 
                         for x in impact_scores) / len(impact_scores)
            consistency_boost = 1 - min(variance / 100, 0.1)  # Reduce for high variance
        else:
            consistency_boost = 0.0
        
        return min(base_reliability + occurrence_boost + consistency_boost, 1.0)
    
    def predict_expected_outcomes(self, similar_events: List[Dict], 
                                  event_entities: List[str]) -> Dict:
        """
        Predict expected outcomes based on similar historical events.
        
        Returns: {
            "expected_winners": [{"entity": str, "confidence": float, "reason": str}],
            "expected_losers": [{"entity": str, "confidence": float, "reason": str}],
            "confidence": float,
            "historical_reliability": float
        }
        """
        expected_winners = {}
        expected_losers = {}
        
        for similar_event in similar_events:
            # Get outcomes from historical occurrences
            for occurrence in similar_event.get("occurrences", []):
                outcomes = self.db.query(HistoricalOutcome).filter(
                    HistoricalOutcome.event_type == similar_event["event_type"],
                    HistoricalOutcome.event_date <= datetime.fromisoformat(occurrence["event_date"])
                ).all()
                
                for outcome in outcomes:
                    if outcome.entity.name in event_entities or True:  # Include all affected entities
                        confidence = (
                            similar_event["similarity_score"] * 
                            outcome.impact_score * 
                            similar_event["confidence_score"]
                        )
                        
                        entity_key = outcome.entity.name
                        
                        if outcome.impact_direction == "POSITIVE":
                            if entity_key not in expected_winners:
                                expected_winners[entity_key] = {"confidence": 0, "reasons": []}
                            expected_winners[entity_key]["confidence"] = max(
                                expected_winners[entity_key]["confidence"],
                                confidence
                            )
                            expected_winners[entity_key]["reasons"].append(
                                f"Similar event on {occurrence['event_date']}"
                            )
                        else:
                            if entity_key not in expected_losers:
                                expected_losers[entity_key] = {"confidence": 0, "reasons": []}
                            expected_losers[entity_key]["confidence"] = max(
                                expected_losers[entity_key]["confidence"],
                                confidence
                            )
                            expected_losers[entity_key]["reasons"].append(
                                f"Similar event on {occurrence['event_date']}"
                            )
        
        # Convert to sorted lists
        winners_list = [
            {
                "entity": name,
                "confidence": min(data["confidence"], 1.0),
                "reason": "; ".join(data["reasons"][:2])
            }
            for name, data in expected_winners.items()
        ]
        
        losers_list = [
            {
                "entity": name,
                "confidence": min(data["confidence"], 1.0),
                "reason": "; ".join(data["reasons"][:2])
            }
            for name, data in expected_losers.items()
        ]
        
        # Calculate overall confidence
        all_confidences = [w["confidence"] for w in winners_list] + [l["confidence"] for l in losers_list]
        overall_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        # Calculate historical reliability
        pattern_reliabilities = [
            self.calculate_historical_reliability(se["pattern_id"])
            for se in similar_events
        ]
        historical_reliability = (
            sum(pattern_reliabilities) / len(pattern_reliabilities) 
            if pattern_reliabilities else 0.0
        )
        
        return {
            "expected_winners": sorted(winners_list, key=lambda x: x["confidence"], reverse=True),
            "expected_losers": sorted(losers_list, key=lambda x: x["confidence"], reverse=True),
            "confidence": overall_confidence,
            "historical_reliability": historical_reliability,
            "similar_events_count": len(similar_events)
        }
    
    def record_historical_outcome(self, event_type: str, entity_id: int,
                                  impact_direction: str, impact_score: float,
                                  outcome_strength: str, theme_name: str = None,
                                  market_regime: str = "UNKNOWN") -> bool:
        """Record a historical outcome for learning"""
        try:
            outcome = HistoricalOutcome(
                event_type=event_type,
                theme_name=theme_name,
                entity_id=entity_id,
                impact_direction=impact_direction,
                impact_score=impact_score,
                outcome_strength=outcome_strength,
                event_date=datetime.utcnow(),
                market_regime=market_regime,
                observation_date=datetime.utcnow()
            )
            self.db.add(outcome)
            self.db.commit()
            logger.info(f"Recorded historical outcome for entity {entity_id}")
            return True
        except Exception as e:
            logger.error(f"Error recording historical outcome: {str(e)}")
            self.db.rollback()
            return False
    
    def _calculate_overlap(self, current_list: List[str], historical_str: str) -> float:
        """Calculate overlap between current items and historical description"""
        if not current_list or not historical_str:
            return 0.0
        
        overlap_count = sum(
            1 for item in current_list
            if item.lower() in historical_str.lower()
        )
        
        return overlap_count / len(current_list) if current_list else 0.0
