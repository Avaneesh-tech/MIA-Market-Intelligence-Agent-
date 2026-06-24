from sqlalchemy.orm import Session
from models.entity import Entity, EntityRelationship

class SectorMapper:
    def __init__(self):
        self.static_mappings = {
            "Energy": ["ONGC", "Oil India", "Reliance"],
            "IT": ["TCS", "Infosys", "Wipro"],
            "Chemicals": ["Asian Paints", "Pidilite"],
            "Aviation": ["IndiGo", "SpiceJet"],
            "Banking": ["HDFC Bank", "ICICI Bank", "SBI"]
        }

    def seed_mappings(self, db: Session):
        for sector_name, companies in self.static_mappings.items():
            sector_entity = self._get_or_create(db, sector_name, "SECTOR")
            for company_name in companies:
                company_entity = self._get_or_create(db, company_name, "COMPANY")
                self._create_relationship(db, company_entity.id, sector_entity.id, "SECTOR_MEMBER")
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
            rel = EntityRelationship(
                source_entity_id=source_id,
                target_entity_id=target_id,
                relationship_type=rel_type,
                relationship_strength=0.9,
                confidence_score=1.0
            )
            db.add(rel)
