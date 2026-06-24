from sqlalchemy.orm import Session

from graph.graph_repository import GraphRepository
from models.entity import Entity, EntityRelationship, EventImpact
from models.event import MarketEvent
from models.theme import Theme


class GraphBuilder:
    ENTITY_LABEL_MAP = {
        "COMPANY": "Company",
        "PERSON": "Person",
        "COUNTRY": "Country",
        "COMMODITY": "Commodity",
        "SECTOR": "Sector",
        "TECHNOLOGY": "Technology",
        "POLICY": "Policy",
        "THEME": "Theme",
        "INDEX": "Sector",
    }

    RELATIONSHIP_MAP = {
        "SUPPLIER": "SUPPLIES",
        "CUSTOMER": "DEPENDS_ON",
        "COMPETITOR": "COMPETES_WITH",
        "SECTOR_MEMBER": "CONNECTED_TO",
        "INDEX_MEMBER": "CONNECTED_TO",
        "COMMODITY_EXPOSED": "DEPENDS_ON",
        "REGULATED_BY": "REGULATED_BY",
        "INVESTED_IN": "INVESTED_IN",
    }

    def __init__(self, repository: GraphRepository | None = None) -> None:
        self.repository = repository or GraphRepository()

    def sync_all(self, db: Session) -> dict[str, int]:
        self.repository.create_constraints()
        entities = db.query(Entity).all()
        events = db.query(MarketEvent).all()
        themes = db.query(Theme).all()
        relationships = db.query(EntityRelationship).all()
        impacts = db.query(EventImpact).all()

        for entity in entities:
            self.sync_entity(entity)
        for theme in themes:
            self.sync_theme(theme)
        for event in events:
            self.sync_event(db, event.event_id)
        for relationship in relationships:
            self.sync_entity_relationship(db, relationship)
        for impact in impacts:
            self.sync_event_impact(db, impact)

        return {
            "entities": len(entities),
            "events": len(events),
            "themes": len(themes),
            "relationships": len(relationships),
            "impacts": len(impacts),
        }

    def sync_entity(self, entity: Entity) -> None:
        self.repository.merge_node(
            self._entity_label(entity.entity_type),
            f"entity:{entity.id}",
            {"id": f"entity:{entity.id}", "sql_id": entity.id, "name": entity.name, "entity_type": entity.entity_type},
        )

    def sync_theme(self, theme: Theme) -> None:
        self.repository.merge_node(
            "Theme",
            f"theme:{theme.theme_id}",
            {
                "id": f"theme:{theme.theme_id}",
                "theme_id": theme.theme_id,
                "name": theme.theme_name,
                "status": theme.status,
                "strength_score": theme.strength_score,
            },
        )

    def sync_event(self, db: Session, event_id: str) -> None:
        event = db.query(MarketEvent).filter(MarketEvent.event_id == event_id).first()
        if not event:
            return
        self.repository.merge_node(
            "Event",
            f"event:{event.event_id}",
            {
                "id": f"event:{event.event_id}",
                "event_id": event.event_id,
                "name": event.title,
                "event_type": event.event_type,
                "description": event.description,
                "source_url": event.source_url,
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                "confidence": event.confidence,
            },
        )
        for impact in db.query(EventImpact).filter(EventImpact.event_id == event_id).all():
            self.sync_event_impact(db, impact)

    def sync_entity_relationship(self, db: Session, relationship: EntityRelationship) -> None:
        source = db.query(Entity).filter(Entity.id == relationship.source_entity_id).first()
        target = db.query(Entity).filter(Entity.id == relationship.target_entity_id).first()
        if not source or not target:
            return
        self.sync_entity(source)
        self.sync_entity(target)
        self.repository.merge_relationship(
            self._entity_label(source.entity_type),
            f"entity:{source.id}",
            self.RELATIONSHIP_MAP.get(relationship.relationship_type.upper(), "CONNECTED_TO"),
            self._entity_label(target.entity_type),
            f"entity:{target.id}",
            {
                "sql_relationship_id": relationship.id,
                "source_relationship_type": relationship.relationship_type,
                "relationship_strength": relationship.relationship_strength,
                "confidence_score": relationship.confidence_score,
            },
        )

    def sync_event_impact(self, db: Session, impact: EventImpact) -> None:
        event = db.query(MarketEvent).filter(MarketEvent.event_id == impact.event_id).first()
        entity = db.query(Entity).filter(Entity.id == impact.entity_id).first()
        if not event or not entity:
            return
        self.sync_entity(entity)
        self.repository.merge_node("Event", f"event:{event.event_id}", {"id": f"event:{event.event_id}", "name": event.title})
        self.repository.merge_relationship(
            "Event",
            f"event:{event.event_id}",
            "IMPACTED_BY",
            self._entity_label(entity.entity_type),
            f"entity:{entity.id}",
            {
                "sql_impact_id": impact.id,
                "impact_type": impact.impact_type,
                "impact_level": impact.impact_level,
                "impact_score": impact.impact_score,
                "impact_order": impact.impact_order,
                "impact_mechanism": impact.impact_mechanism,
                "relationship_path": impact.relationship_path,
                "confidence_score": impact.confidence_score,
            },
        )

    def _entity_label(self, entity_type: str) -> str:
        return self.ENTITY_LABEL_MAP.get((entity_type or "").upper(), "Company")
