from memory.memory_models import MemorySearchResult, MemoryType
from memory.memory_service import MemoryService


class MemoryRetrievalService:
    def __init__(self, memory_service: MemoryService | None = None) -> None:
        self.memory_service = memory_service or MemoryService()

    def similar_events(self, query: str, limit: int = 10) -> list[MemorySearchResult]:
        return self.memory_service.search(query=query, memory_type=MemoryType.EVENT, limit=limit)

    def recall_theme(self, theme: str, limit: int = 10) -> list[MemorySearchResult]:
        return self.memory_service.search(query=theme, limit=limit)

    def portfolio_context(self, portfolio_id: int, query: str, limit: int = 10) -> list[MemorySearchResult]:
        return self.memory_service.search(query=query, portfolio_id=portfolio_id, limit=limit)
