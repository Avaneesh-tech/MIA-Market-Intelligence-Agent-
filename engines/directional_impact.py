from sqlalchemy.orm import Session
from typing import Optional, List, Dict
from models.entity import Entity
from models.impact_direction import ImpactRelationship
from engines.base import OpenRouterClient
from core.logger import logger
import json

class DirectionalImpactEngine:
    """
    Determines directional impact of events on entities.
    Models whether impacts are positive/negative and direct/inverse.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.llm_client = OpenRouterClient()
        self.impact_cache = {}
    
    def determine_direction(self, source_entity_name: str, target_entity_name: str,
                          relationship_type: str) -> Optional[Dict]:
        """
        Determine the direction of impact from source to target entity.
        Returns: {
            "entity": target_entity_name,
            "impact_direction": "POSITIVE|NEGATIVE|INVERSE|DIRECT",
            "reason": explanation,
            "confidence": 0.0-1.0,
            "impact_strength": 0.0-1.0
        }
        """
        # Check cache first
        cache_key = f"{source_entity_name}_{target_entity_name}_{relationship_type}"
        if cache_key in self.impact_cache:
            return self.impact_cache[cache_key]
        
        # Get or create entities
        source_entity = self._get_or_create_entity(source_entity_name)
        target_entity = self._get_or_create_entity(target_entity_name)
        
        if not source_entity or not target_entity:
            return None
        
        # Check database for existing relationship
        existing = self.db.query(ImpactRelationship).filter(
            ImpactRelationship.source_entity_id == source_entity.id,
            ImpactRelationship.target_entity_id == target_entity.id,
            ImpactRelationship.relationship_type == relationship_type
        ).first()
        
        if existing:
            result = {
                "entity": target_entity_name,
                "impact_direction": existing.impact_direction,
                "reason": existing.reason,
                "confidence": existing.confidence_score,
                "impact_strength": existing.impact_strength,
                "source": "database"
            }
            self.impact_cache[cache_key] = result
            return result
        
        # Use LLM to determine direction
        direction_result = self._llm_determine_direction(
            source_entity_name, target_entity_name, relationship_type
        )
        
        if direction_result:
            # Store in database
            impact_rel = ImpactRelationship(
                source_entity_id=source_entity.id,
                target_entity_id=target_entity.id,
                relationship_type=relationship_type,
                impact_direction=direction_result["impact_direction"],
                impact_strength=direction_result["impact_strength"],
                confidence_score=direction_result["confidence"],
                reason=direction_result["reason"]
            )
            self.db.add(impact_rel)
            self.db.commit()
            
            self.impact_cache[cache_key] = direction_result
            return direction_result
        
        return None
    
    def calculate_directional_effect(self, source_event_direction: str,
                                     impact_relationship: Dict) -> Dict:
        """
        Calculate the actual effect on target entity given the source event direction.
        
        source_event_direction: "UP" or "DOWN"
        impact_relationship: from determine_direction()
        
        Returns: {
            "target_direction": "UP|DOWN|NEUTRAL",
            "confidence": 0.0-1.0,
            "reason": explanation
        }
        """
        impact_dir = impact_relationship["impact_direction"]
        
        if impact_dir == "DIRECT":
            # Positive = UP -> UP, DOWN -> DOWN
            target_direction = source_event_direction
        elif impact_dir == "INVERSE":
            # Negative = UP -> DOWN, DOWN -> UP
            target_direction = "DOWN" if source_event_direction == "UP" else "UP"
        elif impact_dir == "POSITIVE":
            # Always benefits
            target_direction = "UP"
        elif impact_dir == "NEGATIVE":
            # Always suffers
            target_direction = "DOWN"
        else:
            target_direction = "NEUTRAL"
        
        return {
            "target_direction": target_direction,
            "confidence": impact_relationship["confidence"] * impact_relationship["impact_strength"],
            "reason": impact_relationship["reason"],
            "relationship": impact_relationship
        }
    
    def calculate_positive_exposure(self, event_description: str, 
                                   affected_entities: List[str]) -> List[Dict]:
        """
        Identify which entities benefit from the event.
        Returns list of beneficiaries with confidence scores.
        """
        beneficiaries = []
        
        for entity_name in affected_entities:
            direction = self.determine_direction(event_description, entity_name, "event_impact")
            if direction and direction["impact_direction"] in ["POSITIVE", "DIRECT"]:
                beneficiaries.append({
                    "entity": entity_name,
                    "reason": direction["reason"],
                    "confidence": direction["confidence"],
                    "impact_strength": direction["impact_strength"]
                })
        
        return sorted(beneficiaries, key=lambda x: x["confidence"], reverse=True)
    
    def calculate_negative_exposure(self, event_description: str,
                                   affected_entities: List[str]) -> List[Dict]:
        """
        Identify which entities suffer from the event.
        Returns list of casualties with confidence scores.
        """
        casualties = []
        
        for entity_name in affected_entities:
            direction = self.determine_direction(event_description, entity_name, "event_impact")
            if direction and direction["impact_direction"] in ["NEGATIVE", "INVERSE"]:
                casualties.append({
                    "entity": entity_name,
                    "reason": direction["reason"],
                    "confidence": direction["confidence"],
                    "impact_strength": direction["impact_strength"]
                })
        
        return sorted(casualties, key=lambda x: x["confidence"], reverse=True)
    
    def get_all_relationships_for_entity(self, entity_name: str) -> List[Dict]:
        """Get all directional relationships for a given entity"""
        entity = self.db.query(Entity).filter(
            Entity.name.ilike(entity_name)
        ).first()
        
        if not entity:
            return []
        
        relationships = self.db.query(ImpactRelationship).filter(
            (ImpactRelationship.source_entity_id == entity.id) |
            (ImpactRelationship.target_entity_id == entity.id)
        ).all()
        
        result = []
        for rel in relationships:
            result.append({
                "source": rel.source_entity.name,
                "target": rel.target_entity.name,
                "relationship_type": rel.relationship_type,
                "impact_direction": rel.impact_direction,
                "impact_strength": rel.impact_strength,
                "confidence": rel.confidence_score,
                "reason": rel.reason
            })
        
        return result
    
    def _llm_determine_direction(self, source: str, target: str, 
                                 relationship_type: str) -> Optional[Dict]:
        """Use LLM to determine impact direction"""
        prompt = f"""Analyze the financial impact relationship:
        
        Source: {source}
        Target: {target}
        Relationship: {relationship_type}
        
        Determine:
        1. If {source} goes UP, does {target} go UP (DIRECT) or DOWN (INVERSE)?
        2. Is the relationship always positive/negative or does it depend on direction?
        3. How strong is this relationship (0.1-1.0)?
        4. What is your confidence in this assessment (0.0-1.0)?
        
        Respond with JSON:
        {{
            "impact_direction": "POSITIVE|NEGATIVE|INVERSE|DIRECT",
            "impact_strength": 0.0-1.0,
            "confidence": 0.0-1.0,
            "reason": "explanation"
        }}
        """
        
        try:
            result = self.llm_client.extract_json(prompt)
            if result and "impact_direction" in result:
                return {
                    "entity": target,
                    "impact_direction": result["impact_direction"],
                    "impact_strength": result.get("impact_strength", 0.7),
                    "confidence": result.get("confidence", 0.6),
                    "reason": result.get("reason", ""),
                    "source": "llm"
                }
        except Exception as e:
            logger.error(f"LLM direction determination failed: {str(e)}")
        
        return None
    
    def _get_or_create_entity(self, entity_name: str) -> Optional[Entity]:
        """Get or create an entity"""
        entity = self.db.query(Entity).filter(
            Entity.name.ilike(entity_name)
        ).first()
        
        if not entity:
            try:
                entity = Entity(name=entity_name, entity_type="UNKNOWN")
                self.db.add(entity)
                self.db.commit()
            except Exception as e:
                logger.error(f"Error creating entity: {str(e)}")
                self.db.rollback()
                return None
        
        return entity
    
    def create_impact_relationship(self, source_entity_id: int, target_entity_id: int,
                                   relationship_type: str, impact_direction: str,
                                   impact_strength: float, confidence_score: float,
                                   reason: str = "") -> bool:
        """Manually create an impact relationship"""
        try:
            existing = self.db.query(ImpactRelationship).filter(
                ImpactRelationship.source_entity_id == source_entity_id,
                ImpactRelationship.target_entity_id == target_entity_id,
                ImpactRelationship.relationship_type == relationship_type
            ).first()
            
            if existing:
                logger.warning("Impact relationship already exists")
                return False
            
            rel = ImpactRelationship(
                source_entity_id=source_entity_id,
                target_entity_id=target_entity_id,
                relationship_type=relationship_type,
                impact_direction=impact_direction,
                impact_strength=impact_strength,
                confidence_score=confidence_score,
                reason=reason
            )
            self.db.add(rel)
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Error creating impact relationship: {str(e)}")
            self.db.rollback()
            return False
