from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from models.learning import AgentAccuracy, ForecastAccuracy, Prediction, PredictionOutcome


class OutcomeValidationEngine:
    def resolve_prediction(
        self,
        db: Session,
        prediction_id: int,
        actual_outcome: str,
        outcome_value: float | None = None,
        evidence: str | None = None,
        accuracy_score: float | None = None,
    ) -> dict[str, Any]:
        prediction = db.query(Prediction).filter(Prediction.id == prediction_id).first()
        if not prediction:
            raise ValueError(f"Prediction {prediction_id} not found")
        score = self._score_prediction(prediction, actual_outcome, outcome_value) if accuracy_score is None else self._clamp(accuracy_score)
        prediction.resolved = True
        prediction.actual_outcome = actual_outcome
        prediction.accuracy_score = score
        outcome = PredictionOutcome(
            prediction_id=prediction.id,
            actual_outcome=actual_outcome,
            outcome_value=outcome_value,
            accuracy_score=score,
            evidence=evidence,
        )
        db.add(outcome)
        self._update_agent_accuracy(db, prediction.predicted_by, prediction.confidence, score)
        self._update_forecast_accuracy(db, prediction.prediction_type, prediction.calibrated_confidence or prediction.confidence, score)
        db.commit()
        return {"prediction_id": prediction.id, "accuracy_score": score, "resolved_at": datetime.now(timezone.utc)}

    def validate_due_predictions(self, db: Session, actuals_by_prediction_id: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
        results = []
        for prediction_id, actual in actuals_by_prediction_id.items():
            results.append(
                self.resolve_prediction(
                    db,
                    prediction_id=prediction_id,
                    actual_outcome=str(actual.get("actual_outcome", "")),
                    outcome_value=actual.get("outcome_value"),
                    evidence=actual.get("evidence"),
                    accuracy_score=actual.get("accuracy_score"),
                )
            )
        return results

    def accuracy_summary(self, db: Session) -> dict[str, Any]:
        predictions = db.query(Prediction).count()
        resolved = db.query(Prediction).filter(Prediction.resolved == True).count()
        outcomes = db.query(PredictionOutcome).all()
        avg_accuracy = sum(row.accuracy_score for row in outcomes) / len(outcomes) if outcomes else 0.0
        return {
            "prediction_count": predictions,
            "resolved_count": resolved,
            "forecast_accuracy": round(avg_accuracy, 3),
            "agent_accuracy": [self._agent_payload(row) for row in db.query(AgentAccuracy).order_by(AgentAccuracy.reliability_score.desc()).all()],
            "forecast_type_accuracy": [self._forecast_payload(row) for row in db.query(ForecastAccuracy).order_by(ForecastAccuracy.reliability_score.desc()).all()],
        }

    def _score_prediction(self, prediction: Prediction, actual_outcome: str, outcome_value: float | None) -> float:
        text = actual_outcome.lower()
        if outcome_value is not None:
            return self._clamp(outcome_value)
        positive_markers = ("true", "correct", "outperform", "increased", "materialized", "yes")
        negative_markers = ("false", "incorrect", "underperform", "failed", "no")
        if any(marker in text for marker in positive_markers):
            return 0.92
        if any(marker in text for marker in negative_markers):
            return 0.08
        return 0.5

    def _update_agent_accuracy(self, db: Session, agent_name: str, confidence: float, accuracy_score: float) -> None:
        row = db.query(AgentAccuracy).filter(AgentAccuracy.agent_name == agent_name).first()
        if not row:
            row = AgentAccuracy(agent_name=agent_name)
            db.add(row)
            db.flush()
        previous_count = row.prediction_count
        row.prediction_count += 1
        row.success_count += 1 if accuracy_score >= 0.6 else 0
        row.success_rate = row.success_count / row.prediction_count
        confidence_error = abs(self._clamp(confidence) - accuracy_score)
        confidence_accuracy = 1.0 - confidence_error
        row.confidence_accuracy = ((row.confidence_accuracy * previous_count) + confidence_accuracy) / row.prediction_count
        row.reliability_score = round((row.success_rate * 0.65) + (row.confidence_accuracy * 0.35), 3)

    def _update_forecast_accuracy(self, db: Session, forecast_type: str, confidence: float, accuracy_score: float) -> None:
        row = db.query(ForecastAccuracy).filter(ForecastAccuracy.forecast_type == forecast_type).first()
        if not row:
            row = ForecastAccuracy(forecast_type=forecast_type)
            db.add(row)
            db.flush()
        previous_count = row.prediction_count
        row.prediction_count += 1
        row.average_accuracy = ((row.average_accuracy * previous_count) + accuracy_score) / row.prediction_count
        brier = (self._clamp(confidence) - accuracy_score) ** 2
        row.brier_score = ((row.brier_score * previous_count) + brier) / row.prediction_count
        row.reliability_score = round(max(0.0, min(1.0, (row.average_accuracy * 0.7) + ((1 - row.brier_score) * 0.3))), 3)

    def _agent_payload(self, row: AgentAccuracy) -> dict[str, Any]:
        return {"agent_name": row.agent_name, "prediction_count": row.prediction_count, "success_rate": row.success_rate, "confidence_accuracy": row.confidence_accuracy, "reliability_score": row.reliability_score}

    def _forecast_payload(self, row: ForecastAccuracy) -> dict[str, Any]:
        return {"forecast_type": row.forecast_type, "prediction_count": row.prediction_count, "average_accuracy": row.average_accuracy, "brier_score": row.brier_score, "reliability_score": row.reliability_score}

    def _clamp(self, value: float) -> float:
        return max(0.0, min(1.0, float(value)))
