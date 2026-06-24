from typing import Any

from graph.graph_repository import GraphRepository


class GraphQueryService:
    def __init__(self, repository: GraphRepository | None = None) -> None:
        self.repository = repository or GraphRepository()

    def get_entity_context(self, entity_id: int, depth: int = 2) -> dict[str, Any]:
        return self.repository.get_entity_subgraph(entity_id=entity_id, depth=depth)

    def get_related_entities(self, entity_id: int, relationship_type: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
        return self.repository.find_related(entity_id=entity_id, relationship_type=relationship_type, limit=limit)

    def get_impact_paths(
        self,
        source_entity_id: int,
        target_entity_id: int | None = None,
        max_depth: int = 4,
    ) -> list[dict[str, Any]]:
        return self.repository.impact_paths(
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            max_depth=max_depth,
        )
