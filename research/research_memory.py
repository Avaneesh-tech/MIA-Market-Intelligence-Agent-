from memory.memory_models import MemoryRecord, MemoryType
from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from models.learning import ResearchMission


class ResearchMemory:
    def store_mission(self, mission: ResearchMission) -> bool:
        try:
            MemoryService().upsert(
                MemoryRecord(
                    id=f"research_mission:{mission.id}",
                    memory_type=MemoryType.RESEARCH_NOTE,
                    text=mission.final_report or mission.objective,
                    metadata={"mission_title": mission.mission_title, "confidence": mission.confidence},
                )
            )
            return True
        except MemoryStoreUnavailableError:
            return False
