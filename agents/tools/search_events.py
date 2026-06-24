from sqlalchemy.orm import Session

from models.event import MarketEvent


def search_events(db: Session, query: str, limit: int = 10) -> list[dict]:
    like_query = f"%{query}%"
    events = (
        db.query(MarketEvent)
        .filter((MarketEvent.title.ilike(like_query)) | (MarketEvent.description.ilike(like_query)) | (MarketEvent.event_type.ilike(like_query)))
        .order_by(MarketEvent.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "event_id": event.event_id,
            "title": event.title,
            "event_type": event.event_type,
            "description": event.description,
            "timestamp": event.timestamp,
            "confidence": event.confidence,
        }
        for event in events
    ]
