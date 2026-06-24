from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from engines.confidence_calibration_engine import ConfidenceCalibrationEngine
from models.learning import Prediction


class PredictionTrackingEngine:
    def create_prediction(
        self,
        db: Session,
        prediction_type: str,
        prediction_text: str,
        confidence: float,
        event_id: str | None = None,
        predicted_by: str = "Jarvis",
        expected_resolution_date: datetime | None = None,
        horizon_days: int = 30,
    ) -> Prediction:
        resolution_date = expected_resolution_date or datetime.now(timezone.utc) + timedelta(days=horizon_days)
        calibrated = ConfidenceCalibrationEngine().calibrate_confidence(db, predicted_by, prediction_type, confidence)
        prediction = Prediction(
            event_id=event_id,
            prediction_type=prediction_type,
            prediction_text=prediction_text,
            confidence=self._clamp(confidence),
            calibrated_confidence=calibrated,
            predicted_by=predicted_by,
            expected_resolution_date=resolution_date,
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        return prediction

    def list_predictions(self, db: Session, resolved: bool | None = None, limit: int = 100) -> list[Prediction]:
        query = db.query(Prediction).order_by(Prediction.predicted_at.desc())
        if resolved is not None:
            query = query.filter(Prediction.resolved == resolved)
        return query.limit(limit).all()

    def due_predictions(self, db: Session, now: datetime | None = None, limit: int = 100) -> list[Prediction]:
        now = now or datetime.now(timezone.utc)
        return (
            db.query(Prediction)
            .filter(Prediction.resolved == False, Prediction.expected_resolution_date <= now)
            .order_by(Prediction.expected_resolution_date.asc())
            .limit(limit)
            .all()
        )

    def serialize_prediction(self, prediction: Prediction) -> dict[str, Any]:
        return {
            "id": prediction.id,
            "event_id": prediction.event_id,
            "prediction_type": prediction.prediction_type,
            "prediction_text": prediction.prediction_text,
            "confidence": prediction.confidence,
            "calibrated_confidence": prediction.calibrated_confidence,
            "predicted_by": prediction.predicted_by,
            "predicted_at": prediction.predicted_at,
            "expected_resolution_date": prediction.expected_resolution_date,
            "resolved": prediction.resolved,
            "actual_outcome": prediction.actual_outcome,
            "accuracy_score": prediction.accuracy_score,
        }

    def _clamp(self, value: float) -> float:
        return max(0.0, min(1.0, float(value)))
