import json
from typing import Any

from sqlalchemy.orm import Session

from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from models.learning import WatchtowerAlert


class AlertEngine:
    def create_alert_if_needed(self, db: Session, signal: dict[str, Any], threshold: float) -> WatchtowerAlert | None:
        impact_score = float(signal.get("signal_score", 0.0))
        if impact_score < threshold:
            return None
        subject = str(signal.get("subject", "Unknown"))
        historical_context = self._historical_context(subject)
        alert = WatchtowerAlert(
            alert_type=str(signal.get("signal_type", "Signal")),
            subject=subject,
            importance=float(signal.get("importance", 0.0)),
            urgency=float(signal.get("urgency", 0.0)),
            impact_score=impact_score,
            message=f"{subject} triggered {signal.get('signal_type')} with score {impact_score:.1f}.",
            why_it_matters=self._why_it_matters(signal),
            affected_entities=json.dumps([subject]),
            historical_context=historical_context,
            recommended_action=self._recommended_action(signal),
            confidence=min(1.0, max(0.1, impact_score / 100.0)),
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    def serialize(self, alert: WatchtowerAlert) -> dict[str, Any]:
        return {
            "id": alert.id,
            "alert_type": alert.alert_type,
            "subject": alert.subject,
            "importance": alert.importance,
            "urgency": alert.urgency,
            "impact_score": alert.impact_score,
            "what_happened": alert.message,
            "why_it_matters": alert.why_it_matters,
            "who_is_affected": json.loads(alert.affected_entities or "[]"),
            "historical_context": alert.historical_context,
            "recommended_action": alert.recommended_action,
            "confidence": alert.confidence,
            "created_at": alert.created_at,
            "acknowledged": alert.acknowledged,
        }

    def _historical_context(self, subject: str) -> str | None:
        try:
            memories = MemoryService().search(subject, limit=3)
            if not memories:
                return None
            return " | ".join(memory.text[:180] for memory in memories)
        except MemoryStoreUnavailableError:
            return None

    def _why_it_matters(self, signal: dict[str, Any]) -> str:
        count = signal.get("event_count", 0)
        return f"Watchtower detected {count} recent relevant event(s), indicating a possible change in risk, opportunity, or attention velocity."

    def _recommended_action(self, signal: dict[str, Any]) -> str:
        if float(signal.get("urgency", 0.0)) >= 0.75:
            return "Escalate to Chief of Staff and open a research mission immediately."
        return "Monitor follow-up events and review portfolio or strategic exposure."
