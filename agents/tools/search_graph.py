from graph.graph_queries import GraphQueryService


def search_graph(entity_id: int, depth: int = 2) -> dict:
    return GraphQueryService().get_entity_context(entity_id=entity_id, depth=depth)
