from sqlalchemy.orm import Session
from models.entity import Entity, EntityRelationship
from core.logger import logger

class RelationshipGraphEngine:
    def __init__(self):
        self.max_depth = 3
        self.confidence_decay = 0.8
        
    def expand_entity_graph(self, db: Session, direct_entities: list[Entity], event_id: str) -> list[dict]:
        """
        Takes a list of direct entities, traverses the graph up to max_depth,
        and returns a list of dictionaries representing the impacts.
        """
        logger.info(f"Expanding graph for event {event_id} with {len(direct_entities)} direct entities")
        
        impacts = []
        visited = set()
        
        # Add direct entities (Order 1)
        for entity in direct_entities:
            visited.add(entity.id)
            impacts.append({
                "entity": entity,
                "impact_order": 1,
                "impact_mechanism": "Direct impact identified from event.",
                "relationship_path": entity.name,
                "confidence_score": 1.0,
                "relationship_strength": 1.0
            })
            
            # Start recursion for order 2
            self._traverse(db, entity, 2, 1.0, entity.name, visited, impacts)
            
        return impacts

    def _traverse(self, db: Session, current_entity: Entity, current_depth: int, 
                  current_confidence: float, path: str, visited: set, impacts: list):
        if current_depth > self.max_depth:
            return
            
        # Find all relationships where current_entity is the source or target
        # For simplicity, we assume bi-directional traversal for some relationships
        # but let's query where source_entity_id == current_entity.id for strict directional ones
        # or target_entity_id == current_entity.id for backward propagation.
        # Let's query both and treat them accordingly.
        
        outgoing = db.query(EntityRelationship).filter(EntityRelationship.source_entity_id == current_entity.id).all()
        incoming = db.query(EntityRelationship).filter(EntityRelationship.target_entity_id == current_entity.id).all()
        
        rels = outgoing + incoming
        
        for rel in rels:
            # Determine neighbor
            is_outgoing = (rel.source_entity_id == current_entity.id)
            neighbor_id = rel.target_entity_id if is_outgoing else rel.source_entity_id
            
            if neighbor_id in visited:
                continue
                
            neighbor_entity = db.query(Entity).filter(Entity.id == neighbor_id).first()
            if not neighbor_entity:
                continue
                
            visited.add(neighbor_id)
            
            # Calculate decayed values
            rel_strength = rel.relationship_strength
            new_confidence = current_confidence * rel.confidence_score * self.confidence_decay
            
            # Determine mechanism and path based on direction and type
            direction_str = "→" if is_outgoing else "←"
            step_desc = f"[{rel.relationship_type}] {direction_str} {neighbor_entity.name}"
            new_path = f"{path} {step_desc}"
            
            impacts.append({
                "entity": neighbor_entity,
                "impact_order": current_depth,
                "impact_mechanism": f"Propagated via {rel.relationship_type} relationship.",
                "relationship_path": new_path,
                "confidence_score": new_confidence,
                "relationship_strength": rel_strength
            })
            
            # Recurse
            self._traverse(db, neighbor_entity, current_depth + 1, new_confidence, new_path, visited, impacts)

    def calculate_relationship_strength(self, entity1_id: int, entity2_id: int) -> float:
        """Placeholder for historical event patterns future learning"""
        # Could query historical co-movements to boost strength
        return 1.0
