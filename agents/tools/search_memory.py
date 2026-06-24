from memory.memory_models import MemoryType
from memory.memory_service import MemoryService


def search_memory(query: str, memory_type: MemoryType | None = None, limit: int = 10) -> list[dict]:
    results = MemoryService().search(query=query, memory_type=memory_type, limit=limit)
    return [result.model_dump(mode="json") for result in results]
