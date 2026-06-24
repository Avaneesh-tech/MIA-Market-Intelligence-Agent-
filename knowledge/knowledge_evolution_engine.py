from typing import Any

from sqlalchemy.orm import Session

from knowledge.knowledge_repository import KnowledgeRepository
from models.learning import KnowledgeObject, Prediction


class KnowledgeEvolutionEngine:
    def accumulate_from_prediction(self, db: Session, prediction: Prediction) -> KnowledgeObject | None:
        if not prediction.resolved or prediction.accuracy_score is None:
            return None
        object_type = "Validated Finding" if prediction.accuracy_score >= 0.6 else "Rejected Finding"
        content = (
            f"Prediction: {prediction.prediction_text}\n"
            f"Actual outcome: {prediction.actual_outcome}\n"
            f"Accuracy: {prediction.accuracy_score}"
        )
        return KnowledgeRepository().store_object(
            db,
            object_type=object_type,
            subject=prediction.prediction_type,
            content=content,
            source_type="prediction",
            source_id=str(prediction.id),
            confidence=float(prediction.accuracy_score),
        )

    def evolve_confidence(self, db: Session, subject: str) -> dict[str, Any]:
        rows = db.query(KnowledgeObject).filter(KnowledgeObject.subject == subject, KnowledgeObject.superseded == False).all()
        if not rows:
            return {"subject": subject, "knowledge_count": 0, "confidence": 0.0}
        confidence = sum(float(row.confidence) for row in rows) / len(rows)
        return {"subject": subject, "knowledge_count": len(rows), "confidence": round(confidence, 3)}
