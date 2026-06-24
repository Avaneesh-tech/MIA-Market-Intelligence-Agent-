from typing import Any

from sqlalchemy.orm import Session

from agents.cyber_analyst import CyberAnalyst
from agents.market_analyst import MarketAnalyst
from agents.news_analyst import NewsAnalyst
from agents.policy_analyst import PolicyAnalyst
from agents.research_analyst import ResearchAnalyst
from models.learning import Prediction, ResearchMission, WatchtowerAlert


class ChiefOfStaffAgent:
    def __init__(self) -> None:
        self.analysts = [NewsAnalyst(), CyberAnalyst(), MarketAnalyst(), ResearchAnalyst(), PolicyAnalyst()]

    def coordinate(self, event: dict[str, Any]) -> dict[str, Any]:
        findings = [analyst.investigate(event) for analyst in self.analysts]
        confidence = sum(item["confidence"] for item in findings) / max(1, len(findings))
        key_findings = [finding for item in findings for finding in item["findings"] if item["confidence"] >= 0.5]
        if not key_findings:
            key_findings = ["No specialist identified a dominant signal; keep event in monitoring queue."]
        return {
            "event_id": event.get("event_id"),
            "analyst_findings": findings,
            "executive_conclusion": " ".join(key_findings[:4]),
            "confidence": round(confidence, 2),
        }

    def executive_priority_list(self, db: Session) -> dict[str, Any]:
        alerts = db.query(WatchtowerAlert).filter(WatchtowerAlert.acknowledged == False).order_by(WatchtowerAlert.impact_score.desc()).limit(10).all()
        predictions = db.query(Prediction).filter(Prediction.resolved == False).order_by(Prediction.expected_resolution_date.asc()).limit(10).all()
        missions = db.query(ResearchMission).filter(ResearchMission.status.in_(["PENDING", "RUNNING"])).order_by(ResearchMission.created_at.desc()).limit(10).all()
        critical_alerts = [alert for alert in alerts if alert.impact_score >= 85]
        opportunities = [alert for alert in alerts if alert.alert_type in ("Funding Event", "Product Release", "M&A Activity")]
        recommended_actions = [alert.recommended_action for alert in alerts[:5]]
        return {
            "critical_risks": [self._alert_payload(alert) for alert in critical_alerts],
            "opportunities": [self._alert_payload(alert) for alert in opportunities[:5]],
            "watchlist_changes": [self._alert_payload(alert) for alert in alerts[:5]],
            "forecast_updates": [self._prediction_payload(prediction) for prediction in predictions],
            "open_investigations": [self._mission_payload(mission) for mission in missions],
            "recommended_actions": recommended_actions,
        }

    def assign_research_mission(self, db: Session, title: str, objective: str, agents: list[str] | None = None) -> dict[str, Any]:
        from research.mission_manager import MissionManager

        manager = MissionManager()
        mission = manager.create_mission(db, title, objective, agents)
        return manager.serialize(mission)

    def _alert_payload(self, alert: WatchtowerAlert) -> dict[str, Any]:
        return {
            "id": alert.id,
            "alert_type": alert.alert_type,
            "subject": alert.subject,
            "impact_score": alert.impact_score,
            "urgency": alert.urgency,
            "recommended_action": alert.recommended_action,
            "confidence": alert.confidence,
        }

    def _prediction_payload(self, prediction: Prediction) -> dict[str, Any]:
        return {
            "id": prediction.id,
            "prediction_type": prediction.prediction_type,
            "prediction_text": prediction.prediction_text,
            "calibrated_confidence": prediction.calibrated_confidence,
            "expected_resolution_date": prediction.expected_resolution_date,
        }

    def _mission_payload(self, mission: ResearchMission) -> dict[str, Any]:
        return {"id": mission.id, "mission_title": mission.mission_title, "status": mission.status, "confidence": mission.confidence}

