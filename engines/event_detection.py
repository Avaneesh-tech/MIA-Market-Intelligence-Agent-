import uuid
from sqlalchemy.orm import Session
from models.document import RawDocument
from models.event import MarketEvent
from core.database import SessionLocal
from core.logger import logger
from engines.base import OpenRouterClient
from datetime import datetime, timezone

class EventDetectionEngine:
    def __init__(self):
        self.llm_client = OpenRouterClient()

    def process_new_documents(self):
        logger.info("Starting Event Detection Engine")
        db: Session = SessionLocal()
        try:
            # Get documents that haven't been processed yet
            # In a real system, we'd have a processed_flag on raw_documents. 
            # For now, we process recent ones lacking events.
            unprocessed_docs = db.query(RawDocument).filter(
                ~RawDocument.id.in_(db.query(MarketEvent.document_id))
            ).all()

            for doc in unprocessed_docs:
                self.detect_events(db, doc)

            db.commit()
            logger.info("Event Detection Engine completed")
        except Exception as e:
            db.rollback()
            logger.error("Error in Event Detection Engine", error=str(e))
        finally:
            db.close()

    def detect_events(self, db: Session, doc: RawDocument):
        prompt = f"""
        Analyze the following market news document. Determine if it contains any material market events.
        Supported Event Types: IPO, DEMERGER, MERGER, ACQUISITION, BUYBACK, DIVIDEND, MANAGEMENT_CHANGE, 
        EARNINGS_BEAT, EARNINGS_MISS, RATE_CHANGE, RBI_POLICY, SEBI_ACTION, GOVERNMENT_POLICY, 
        EXPORT_BAN, IMPORT_DUTY, CAPEX_ANNOUNCEMENT, DEFENSE_ORDER, INFRASTRUCTURE_ORDER, 
        GEOPOLITICAL_EVENT, CRUDE_OIL_SHOCK, COMMODITY_SHOCK, FII_FLOW_EVENT, DII_FLOW_EVENT, CURRENCY_EVENT.

        Return a JSON object with a list of events under the key 'events'. If no events, return empty list.
        Each event should have: 'event_type', 'title', 'description', 'confidence' (0.0 to 1.0).

        Document Title: {doc.title}
        Content: {doc.content}
        """
        
        result = self.llm_client.extract_json(prompt)
        events = result.get("events", [])
        
        for e in events:
            if "event_type" in e and "title" in e:
                new_event = MarketEvent(
                    event_id=str(uuid.uuid4()),
                    document_id=doc.id,
                    event_type=e["event_type"],
                    title=e["title"],
                    description=e.get("description", ""),
                    source_url=doc.url,
                    timestamp=doc.published_at or datetime.now(timezone.utc),
                    confidence=float(e.get("confidence", 0.0))
                )
                db.add(new_event)
                logger.info(f"Detected event: {e['title']} ({e['event_type']})")
