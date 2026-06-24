from sqlalchemy.orm import Session
from models.entity import Entity, EntityRelationship

class SupplyChainMapper:
    def __init__(self):
        # target is dependent on source (e.g. Maruti is CUSTOMER of Motherson)
        self.static_mappings = [
            {"supplier": "Motherson Sumi", "customer": "Maruti Suzuki", "strength": 0.9},
            {"supplier": "Bosch", "customer": "Tata Motors", "strength": 0.8},
            {"supplier": "Reliance", "customer": "Asian Paints", "strength": 0.7} # Petrochem supplier
        ]

    def seed_mappings(self, db: Session):
        for mapping in self.static_mappings:
            supplier_entity = self._get_or_create(db, mapping["supplier"], "COMPANY")
            customer_entity = self._get_or_create(db, mapping["customer"], "COMPANY")
            self._create_relationship(db, supplier_entity.id, customer_entity.id, "CUSTOMER", mapping["strength"])
            self._create_relationship(db, customer_entity.id, supplier_entity.id, "SUPPLIER", mapping["strength"])
        db.commit()

    def _get_or_create(self, db: Session, name: str, entity_type: str) -> Entity:
        entity = db.query(Entity).filter(Entity.name == name).first()
        if not entity:
            entity = Entity(name=name, entity_type=entity_type)
            db.add(entity)
            db.flush()
        return entity

    def _create_relationship(self, db: Session, source_id: int, target_id: int, rel_type: str, strength: float):
        existing = db.query(EntityRelationship).filter(
            EntityRelationship.source_entity_id == source_id,
            EntityRelationship.target_entity_id == target_id,
            EntityRelationship.relationship_type == rel_type
        ).first()
        if not existing:
            rel = EntityRelationship(
                source_entity_id=source_id,
                target_entity_id=target_id,
                relationship_type=rel_type,
                relationship_strength=strength,
                confidence_score=0.95
            )
            db.add(rel)
