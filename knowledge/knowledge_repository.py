from typing import Any

from sqlalchemy.orm import Session

from graph.graph_repository import GraphRepository
from graph.neo4j_client import Neo4jUnavailableError
from memory.memory_models import MemoryRecord, MemoryType
from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from models.learning import KnowledgeObject


class KnowledgeRepository:
    def store_object(
        self,
        db: Session,
        object_type: str,
        subject: str,
        content: str,
        source_type: str,
        source_id: str | None = None,
        confidence: float = 0.5,
    ) -> KnowledgeObject:
        previous = (
            db.query(KnowledgeObject)
            .filter(KnowledgeObject.subject == subject, KnowledgeObject.object_type == object_type, KnowledgeObject.superseded == False)
            .order_by(KnowledgeObject.version.desc())
            .first()
        )
        version = 1
        if previous:
            previous.superseded = True
            version = previous.version + 1
        obj = KnowledgeObject(
            object_type=object_type,
            subject=subject,
            content=content,
            source_type=source_type,
            source_id=source_id,
            confidence=max(0.0, min(1.0, confidence)),
            version=version,
        )
        db.add(obj)
        db.commit()
        db.refresh(obj)
        self._store_memory(obj)
        self._store_graph(obj)
        return obj

    def search(self, db: Session, subject: str | None = None, object_type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        query = db.query(KnowledgeObject).filter(KnowledgeObject.superseded == False)
        if subject:
            query = query.filter(KnowledgeObject.subject.ilike(f"%{subject}%"))
        if object_type:
            query = query.filter(KnowledgeObject.object_type == object_type)
        return [self.serialize(row) for row in query.order_by(KnowledgeObject.updated_at.desc()).limit(limit).all()]

    def serialize(self, row: KnowledgeObject) -> dict[str, Any]:
        return {
            "id": row.id,
            "object_type": row.object_type,
            "subject": row.subject,
            "content": row.content,
            "source_type": row.source_type,
            "source_id": row.source_id,
            "confidence": row.confidence,
            "version": row.version,
            "superseded": row.superseded,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }

    def _store_memory(self, obj: KnowledgeObject) -> None:
        try:
            MemoryService().upsert(
                MemoryRecord(
                    id=f"knowledge:{obj.id}",
                    memory_type=MemoryType.ANALYST_CONCLUSION,
                    text=f"{obj.subject}\n\n{obj.content}",
                    metadata={"object_type": obj.object_type, "source_type": obj.source_type, "confidence": obj.confidence},
                )
            )
        except MemoryStoreUnavailableError:
            return

    def _store_graph(self, obj: KnowledgeObject) -> None:
        try:
            GraphRepository().merge_node(
                "Theme",
                f"knowledge:{obj.id}",
                {
                    "id": f"knowledge:{obj.id}",
                    "name": obj.subject,
                    "object_type": obj.object_type,
                    "confidence": obj.confidence,
                    "source_type": obj.source_type,
                },
            )
        except (Neo4jUnavailableError, ValueError):
            return
