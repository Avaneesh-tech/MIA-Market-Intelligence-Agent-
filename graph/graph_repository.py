from typing import Any

from graph.neo4j_client import Neo4jClient

NODE_LABELS = {
    "Company",
    "Person",
    "Country",
    "Commodity",
    "Sector",
    "Technology",
    "Policy",
    "Event",
    "Theme",
}

RELATIONSHIP_TYPES = {
    "BENEFITS_FROM",
    "HARMED_BY",
    "SUPPLIES",
    "DEPENDS_ON",
    "COMPETES_WITH",
    "INVESTED_IN",
    "REGULATED_BY",
    "CONNECTED_TO",
    "IMPACTED_BY",
}


class GraphRepository:
    def __init__(self, client: Neo4jClient | None = None) -> None:
        self.client = client or Neo4jClient()

    def create_constraints(self) -> None:
        def op(tx: Any) -> None:
            for label in NODE_LABELS:
                tx.run(f"CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE")

        self.client.write(op)

    def merge_node(self, label: str, node_id: str, properties: dict[str, Any]) -> dict[str, Any]:
        label = self._safe_label(label)
        clean_properties = {key: value for key, value in properties.items() if value is not None}

        def op(tx: Any) -> dict[str, Any]:
            result = tx.run(
                f"""
                MERGE (n:{label} {{id: $id}})
                SET n += $properties
                RETURN properties(n) AS node
                """,
                id=node_id,
                properties=clean_properties,
            )
            record = result.single()
            return dict(record["node"]) if record else {}

        return self.client.write(op)

    def merge_relationship(
        self,
        source_label: str,
        source_id: str,
        relationship_type: str,
        target_label: str,
        target_id: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        source_label = self._safe_label(source_label)
        target_label = self._safe_label(target_label)
        relationship_type = self._safe_relationship(relationship_type)
        clean_properties = {key: value for key, value in (properties or {}).items() if value is not None}

        def op(tx: Any) -> None:
            tx.run(
                f"""
                MATCH (s:{source_label} {{id: $source_id}})
                MATCH (t:{target_label} {{id: $target_id}})
                MERGE (s)-[r:{relationship_type}]->(t)
                SET r += $properties
                """,
                source_id=source_id,
                target_id=target_id,
                properties=clean_properties,
            )

        self.client.write(op)

    def get_entity_subgraph(self, entity_id: int, depth: int = 2) -> dict[str, list[dict[str, Any]]]:
        depth = max(1, min(depth, 5))

        def op(tx: Any) -> dict[str, list[dict[str, Any]]]:
            result = tx.run(
                f"""
                MATCH path=(n {{id: $entity_id}})-[*1..{depth}]-(m)
                WITH collect(path) AS paths
                CALL {{
                  WITH paths
                  UNWIND paths AS p
                  UNWIND nodes(p) AS node
                  RETURN collect(DISTINCT properties(node)) AS nodes
                }}
                CALL {{
                  WITH paths
                  UNWIND paths AS p
                  UNWIND relationships(p) AS rel
                  RETURN collect(DISTINCT {{
                    source: startNode(rel).id,
                    target: endNode(rel).id,
                    type: type(rel),
                    properties: properties(rel)
                  }}) AS relationships
                }}
                RETURN nodes, relationships
                """,
                entity_id=f"entity:{entity_id}",
            )
            record = result.single()
            if not record:
                return {"nodes": [], "relationships": []}
            return {"nodes": list(record["nodes"]), "relationships": list(record["relationships"])}

        return self.client.read(op)

    def find_related(self, entity_id: int, relationship_type: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
        rel_filter = ""
        if relationship_type:
            rel_filter = f":{self._safe_relationship(relationship_type)}"

        def op(tx: Any) -> list[dict[str, Any]]:
            result = tx.run(
                f"""
                MATCH (n {{id: $entity_id}})-[r{rel_filter}]-(m)
                RETURN properties(m) AS node, type(r) AS relationship_type, properties(r) AS relationship
                ORDER BY coalesce(r.confidence_score, 0) DESC
                LIMIT $limit
                """,
                entity_id=f"entity:{entity_id}",
                limit=limit,
            )
            return [dict(record) for record in result]

        return self.client.read(op)

    def impact_paths(self, source_entity_id: int, target_entity_id: int | None = None, max_depth: int = 4) -> list[dict[str, Any]]:
        max_depth = max(1, min(max_depth, 6))
        target_clause = "WHERE target.id = $target_id" if target_entity_id else ""
        params = {"source_id": f"entity:{source_entity_id}", "target_id": f"entity:{target_entity_id}" if target_entity_id else None}

        def op(tx: Any) -> list[dict[str, Any]]:
            result = tx.run(
                f"""
                MATCH path=(source {{id: $source_id}})-[*1..{max_depth}]-(target)
                {target_clause}
                RETURN [node IN nodes(path) | properties(node)] AS nodes,
                       [rel IN relationships(path) | {{type: type(rel), properties: properties(rel)}}] AS relationships,
                       length(path) AS depth
                ORDER BY depth ASC
                LIMIT 20
                """,
                **params,
            )
            return [dict(record) for record in result]

        return self.client.read(op)

    def _safe_label(self, label: str) -> str:
        if label not in NODE_LABELS:
            raise ValueError(f"Unsupported graph node label: {label}")
        return label

    def _safe_relationship(self, relationship_type: str) -> str:
        normalized = relationship_type.upper()
        if normalized not in RELATIONSHIP_TYPES:
            raise ValueError(f"Unsupported graph relationship type: {relationship_type}")
        return normalized
