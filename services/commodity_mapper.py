from sqlalchemy.orm import Session
from models.entity import Entity, EntityRelationship

class CommodityMapper:
    def __init__(self):
        self.static_mappings = {
            "Crude Oil": ["ONGC", "Oil India", "IOC", "BPCL", "HPCL", "IndiGo", "SpiceJet", "Asian Paints", "Pidilite"],
            "Copper": ["Havells", "Polycab", "L&T"],
            "Natural Gas": ["IGL", "MGL", "Chambal Fertilisers", "Coromandel"],
            "Gold": ["Titan", "Kalyan Jewellers", "Muthoot Finance", "Manappuram"]
        }

    def seed_mappings(self, db: Session):
        for commodity_name, companies in self.static_mappings.items():
            commodity_entity = self._get_or_create(db, commodity_name, "COMMODITY")
            for company_name in companies:
                company_entity = self._get_or_create(db, company_name, "COMPANY")
                self._create_relationship(db, company_entity.id, commodity_entity.id, "COMMODITY_EXPOSED")
        db.commit()

    def _get_or_create(self, db: Session, name: str, entity_type: str) -> Entity:
        entity = db.query(Entity).filter(Entity.name == name).first()
        if not entity:
            entity = Entity(name=name, entity_type=entity_type)
            db.add(entity)
            db.flush()
        return entity

    def _create_relationship(self, db: Session, source_id: int, target_id: int, rel_type: str):
        existing = db.query(EntityRelationship).filter(
            EntityRelationship.source_entity_id == source_id,
            EntityRelationship.target_entity_id == target_id,
            EntityRelationship.relationship_type == rel_type
        ).first()
        if not existing:
            # For commodities, strength might vary based on exposure, assuming 0.8 statically for now
            rel = EntityRelationship(
                source_entity_id=source_id,
                target_entity_id=target_id,
                relationship_type=rel_type,
                relationship_strength=0.8,
                confidence_score=0.9
            )
            db.add(rel)
