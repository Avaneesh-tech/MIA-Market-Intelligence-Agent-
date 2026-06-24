import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from models.event import MarketEvent


class SignalDetectionEngine:
    SIGNAL_TERMS = {
        "News Velocity Spike": ("breaking", "alert", "reported", "announced"),
        "Funding Event": ("funding", "raised", "investment", "round"),
        "Hiring Surge": ("hiring", "headcount", "recruit", "talent"),
        "Regulatory Change": ("regulation", "policy", "sebi", "rbi", "law", "approval"),
        "M&A Activity": ("acquisition", "merger", "stake", "takeover"),
        "Product Release": ("launch", "released", "product", "model"),
        "Threat Activity": ("breach", "attack", "malware", "threat", "exploit"),
    }

    def detect_for_subject(self, db: Session, subject: str, lookback_hours: int = 24) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
        events = (
            db.query(MarketEvent)
            .filter(MarketEvent.timestamp >= since)
            .filter((MarketEvent.title.ilike(f"%{subject}%")) | (MarketEvent.description.ilike(f"%{subject}%")))
            .order_by(MarketEvent.timestamp.desc())
            .all()
        )
        signal_scores = {signal: 0.0 for signal in self.SIGNAL_TERMS}
        for event in events:
            text = f"{event.title} {event.description}".lower()
            confidence = float(event.confidence or 0.5)
            for signal, terms in self.SIGNAL_TERMS.items():
                signal_scores[signal] += sum(confidence for term in terms if term in text)
        velocity_score = min(100.0, len(events) * 12.5)
        strongest_signal, signal_strength = max(signal_scores.items(), key=lambda item: item[1])
        signal_score = min(100.0, velocity_score + signal_strength * 20.0)
        importance = min(1.0, signal_score / 100.0)
        urgency = min(1.0, (velocity_score / 100.0) + (signal_strength * 0.1))
        return {
            "subject": subject,
            "signal_type": strongest_signal,
            "event_count": len(events),
            "signal_score": round(signal_score, 2),
            "importance": round(importance, 3),
            "urgency": round(urgency, 3),
            "events": [{"event_id": event.event_id, "title": event.title, "confidence": event.confidence} for event in events[:5]],
            "raw_scores": signal_scores,
        }
