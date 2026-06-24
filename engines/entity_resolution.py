from sqlalchemy.orm import Session
from models.event import MarketEvent
from models.entity import Entity, EventImpact
from core.database import SessionLocal
from core.logger import logger
from engines.base import OpenRouterClient
from engines.relationship_graph import RelationshipGraphEngine

class EntityResolutionEngine:
    def __init__(self):
        self.llm_client = OpenRouterClient()
        self.graph_engine = RelationshipGraphEngine()

    def get_or_create_entity(self, db: Session, name: str, entity_type: str) -> Entity:
        entity = db.query(Entity).filter(Entity.name == name).first()
        if not entity:
            entity = Entity(name=name, entity_type=entity_type)
            db.add(entity)
            db.flush() # Get ID
        return entity

    def process_unresolved_events(self):
        logger.info("Starting Entity Resolution Engine")
        db: Session = SessionLocal()
        try:
            # Find events without impacts resolved
            unresolved_events = db.query(MarketEvent).filter(
                ~MarketEvent.event_id.in_(db.query(EventImpact.event_id))
            ).all()

            for event in unresolved_events:
                self.resolve_entities(db, event)
                
            db.commit()
            logger.info("Entity Resolution Engine completed")
        except Exception as e:
            db.rollback()
            logger.error("Error in Entity Resolution Engine", error=str(e))
        finally:
            db.close()

    def resolve_entities(self, db: Session, event: MarketEvent):
        prompt = f"""
        Given the market event, identify the DIRECTLY impacted entities.
        Do NOT infer secondary or tertiary impacts. Only extract entities explicitly mentioned or directly and immediately affected by the core action.
        Output JSON with 'direct_entities' list.
        Each entity needs: 'entity_name', 'entity_type' (COMPANY, SECTOR, COMMODITY, INDEX).

        Event Title: {event.title}
        Event Description: {event.description}
        """
        
        result = self.llm_client.extract_json(prompt)
        direct_entities_data = result.get("direct_entities", [])
        
        direct_entities = []
        for d_ent in direct_entities_data:
            if "entity_name" in d_ent:
                entity = self.get_or_create_entity(db, d_ent["entity_name"], d_ent.get("entity_type", "COMPANY"))
                direct_entities.append(entity)
                
        # Now use Graph Engine to expand impacts
        impacts = self.graph_engine.expand_entity_graph(db, direct_entities, event.event_id)
        
        for imp in impacts:
            impact_record = EventImpact(
                event_id=event.event_id,
                entity_id=imp["entity"].id,
                impact_type="DIRECT" if imp["impact_order"] == 1 else "INDIRECT",
                impact_level="PENDING_SCORING",
                impact_score=0.0,
                impact_order=imp["impact_order"],
                impact_mechanism=imp["impact_mechanism"],
                relationship_path=imp["relationship_path"],
                confidence_score=imp["confidence_score"]
            )
            db.add(impact_record)
            
        logger.info(f"Resolved {len(impacts)} total impacted entities for event {event.title}")
