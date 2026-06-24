from typing import Any

from sqlalchemy.orm import Session

from models.event import MarketEvent
from models.entity import EventImpact


class TrendDetectionEngine:
    def detect_news_velocity(self, db: Session, event_type: str, lookback_limit: int = 100) -> dict[str, Any]:
        events = db.query(MarketEvent).filter(MarketEvent.event_type == event_type).order_by(MarketEvent.timestamp.desc()).limit(lookback_limit).all()
        velocity = len(events) / max(1, lookback_limit)
        return {"event_type": event_type, "sample_size": len(events), "velocity_score": round(min(1.0, velocity), 3)}

    def detect_theme_shift(self, impacts: list[EventImpact]) -> dict[str, Any]:
        avg_score = sum(float(impact.impact_score) for impact in impacts) / max(1, len(impacts))
        return {"impact_count": len(impacts), "shift_score": round(min(1.0, avg_score / 100.0), 3)}
