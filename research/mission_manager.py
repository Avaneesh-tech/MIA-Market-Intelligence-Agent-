import json
from typing import Any

from sqlalchemy.orm import Session

from models.learning import ResearchMission


class MissionManager:
    DEFAULT_TASKS = (
        "Define the strategic question and decision context",
        "Collect recent events and existing memory",
        "Assign specialist analyst reviews",
        "Cross-validate evidence and identify contradictions",
        "Produce final intelligence report",
        "Store validated conclusions in long-term knowledge",
    )

    def create_mission(self, db: Session, mission_title: str, objective: str, assigned_agents: list[str] | None = None) -> ResearchMission:
        mission = ResearchMission(
            mission_title=mission_title,
            objective=objective,
            status="PENDING",
            assigned_agents=json.dumps(assigned_agents or ["MarketAnalyst", "ResearchAnalyst", "PolicyAnalyst"]),
            tasks=json.dumps(list(self.DEFAULT_TASKS)),
        )
        db.add(mission)
        db.commit()
        db.refresh(mission)
        return mission

    def open_missions(self, db: Session, limit: int = 25) -> list[dict[str, Any]]:
        missions = db.query(ResearchMission).filter(ResearchMission.status.in_(["PENDING", "RUNNING"])).order_by(ResearchMission.created_at.desc()).limit(limit).all()
        return [self.serialize(mission) for mission in missions]

    def serialize(self, mission: ResearchMission) -> dict[str, Any]:
        return {
            "id": mission.id,
            "mission_title": mission.mission_title,
            "objective": mission.objective,
            "status": mission.status,
            "assigned_agents": json.loads(mission.assigned_agents or "[]"),
            "tasks": json.loads(mission.tasks or "[]"),
            "evidence": json.loads(mission.evidence or "[]"),
            "final_report": mission.final_report,
            "confidence": mission.confidence,
            "created_at": mission.created_at,
            "updated_at": mission.updated_at,
        }
