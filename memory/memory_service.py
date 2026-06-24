from typing import Any
from uuid import NAMESPACE_URL, uuid5

from core.config import settings
from core.logger import logger
from memory.memory_embeddings import MemoryEmbeddingService
from memory.memory_models import MemoryRecord, MemorySearchResult, MemoryType


class MemoryStoreUnavailableError(RuntimeError):
    pass


class MemoryService:
    def __init__(self, embedding_service: MemoryEmbeddingService | None = None) -> None:
        self.embedding_service = embedding_service or MemoryEmbeddingService()
        self.collection_name = settings.QDRANT_COLLECTION
        self._client: Any | None = None
        if settings.QDRANT_URL:
            try:
                from qdrant_client import QdrantClient

                self._client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
                self.ensure_collection()
            except Exception as exc:
                logger.error("Failed to initialize Qdrant client", error=str(exc))
                self._client = None
        else:
            logger.warning("Qdrant is not configured; memory operations are disabled")

    @property
    def is_available(self) -> bool:
        return self._client is not None

    def ensure_collection(self) -> None:
        if self._client is None:
            raise MemoryStoreUnavailableError("Qdrant is not configured")
        from qdrant_client.models import Distance, VectorParams

        collections = self._client.get_collections().collections
        if any(collection.name == self.collection_name for collection in collections):
            return
        self._client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=settings.EMBEDDING_DIMENSION, distance=Distance.COSINE),
        )

    def upsert(self, record: MemoryRecord) -> None:
        if self._client is None:
            raise MemoryStoreUnavailableError("Qdrant is not configured")
        from qdrant_client.models import PointStruct

        vector = self.embedding_service.embed_text(record.text)
        payload = record.model_dump(mode="json")
        self._client.upsert(
            collection_name=self.collection_name,
            points=[PointStruct(id=str(uuid5(NAMESPACE_URL, record.id)), vector=vector, payload=payload)],
        )

    def search(
        self,
        query: str,
        memory_type: MemoryType | None = None,
        entity_id: int | None = None,
        portfolio_id: int | None = None,
        limit: int = 10,
    ) -> list[MemorySearchResult]:
        if self._client is None:
            raise MemoryStoreUnavailableError("Qdrant is not configured")
        from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue

        conditions = []
        if memory_type:
            conditions.append(FieldCondition(key="memory_type", match=MatchValue(value=memory_type.value)))
        if entity_id is not None:
            conditions.append(FieldCondition(key="entity_ids", match=MatchAny(any=[entity_id])))
        if portfolio_id is not None:
            conditions.append(FieldCondition(key="portfolio_id", match=MatchValue(value=portfolio_id)))

        query_filter = Filter(must=conditions) if conditions else None
        hits = self._client.search(
            collection_name=self.collection_name,
            query_vector=self.embedding_service.embed_text(query),
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )

        results: list[MemorySearchResult] = []
        for hit in hits:
            payload = hit.payload or {}
            results.append(
                MemorySearchResult(
                    id=str(payload.get("id", hit.id)),
                    score=float(hit.score),
                    memory_type=MemoryType(payload.get("memory_type", MemoryType.RESEARCH_NOTE.value)),
                    text=str(payload.get("text", "")),
                    event_id=payload.get("event_id"),
                    entity_ids=list(payload.get("entity_ids", [])),
                    themes=list(payload.get("themes", [])),
                    portfolio_id=payload.get("portfolio_id"),
                    metadata=dict(payload.get("metadata", {})),
                )
            )
        return results

