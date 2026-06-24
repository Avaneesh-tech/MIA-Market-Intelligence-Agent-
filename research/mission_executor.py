import json
from typing import Any

from sqlalchemy.orm import Session

from agents.chief_of_staff import ChiefOfStaffAgent
from agents.tools.search_events import search_events
from knowledge.knowledge_repository import KnowledgeRepository
from models.learning import ResearchMission
from research.research_memory import ResearchMemory


class MissionExecutor:
    def execute(self, db: Session, mission_id: int) -> dict[str, Any]:
        mission = db.query(ResearchMission).filter(ResearchMission.id == mission_id).first()
        if not mission:
            raise ValueError(f"Mission {mission_id} not found")
        mission.status = "RUNNING"
        events = search_events(db, mission.objective, limit=10)
        analyst_findings = [ChiefOfStaffAgent().coordinate(event) for event in events[:5]]
        evidence = {
            "events": events,
            "analyst_findings": analyst_findings,
            "cross_validation": self._cross_validate(analyst_findings),
        }
        report = self._final_report(mission, evidence)
        mission.evidence = json.dumps(evidence, default=str)
        mission.final_report = report
        mission.confidence = self._confidence(analyst_findings)
        mission.status = "COMPLETED"
        db.commit()
        db.refresh(mission)
        KnowledgeRepository().store_object(
            db,
            object_type="Validated Finding" if mission.confidence >= 0.6 else "Hypothesis",
            subject=mission.mission_title,
            content=report,
            source_type="research_mission",
            source_id=str(mission.id),
            confidence=mission.confidence,
        )
        ResearchMemory().store_mission(mission)
        return {"mission_id": mission.id, "status": mission.status, "confidence": mission.confidence, "final_report": report}

    def _cross_validate(self, findings: list[dict[str, Any]]) -> dict[str, Any]:
        conclusions = [finding.get("executive_conclusion", "") for finding in findings]
        support_count = sum(1 for conclusion in conclusions if conclusion and "No specialist" not in conclusion)
        return {"supporting_findings": support_count, "total_findings": len(findings), "contradictions": []}

    def _final_report(self, mission: ResearchMission, evidence: dict[str, Any]) -> str:
        return (
            f"# Research Mission: {mission.mission_title}\n\n"
            f"Objective: {mission.objective}\n\n"
            f"Events reviewed: {len(evidence['events'])}\n"
            f"Analyst investigations: {len(evidence['analyst_findings'])}\n"
            f"Cross-validation support: {evidence['cross_validation']['supporting_findings']} of {evidence['cross_validation']['total_findings']} findings."
        )

    def _confidence(self, findings: list[dict[str, Any]]) -> float:
        if not findings:
            return 0.35
        return round(sum(float(finding.get("confidence", 0.0)) for finding in findings) / len(findings), 3)
