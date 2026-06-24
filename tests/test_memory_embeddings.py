from memory.memory_embeddings import MemoryEmbeddingService


def test_embedding_is_normalized_and_deterministic():
    service = MemoryEmbeddingService(dimension=16)
    first = service.embed_text("RBI rate cut supports banks")
    second = service.embed_text("RBI rate cut supports banks")

    assert first == second
    assert len(first) == 16
    assert round(sum(value * value for value in first), 6) == 1.0
