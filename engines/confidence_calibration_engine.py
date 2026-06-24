from sqlalchemy.orm import Session

from models.learning import AgentAccuracy, ForecastAccuracy


class ConfidenceCalibrationEngine:
    def calibrate_confidence(self, db: Session, agent_name: str, prediction_type: str, raw_confidence: float) -> float:
        raw = self._clamp(raw_confidence)
        agent = db.query(AgentAccuracy).filter(AgentAccuracy.agent_name == agent_name).first()
        forecast = db.query(ForecastAccuracy).filter(ForecastAccuracy.forecast_type == prediction_type).first()
        reliability_values = []
        if agent and agent.prediction_count >= 5:
            reliability_values.append(float(agent.reliability_score))
        if forecast and forecast.prediction_count >= 5:
            reliability_values.append(float(forecast.reliability_score))
        if not reliability_values:
            return round(raw, 3)
        reliability = sum(reliability_values) / len(reliability_values)
        return round(min(raw, reliability), 3)

    def reliability_ranking(self, db: Session) -> list[dict]:
        rows = db.query(AgentAccuracy).order_by(AgentAccuracy.reliability_score.desc()).all()
        return [
            {
                "agent_name": row.agent_name,
                "prediction_count": row.prediction_count,
                "success_rate": row.success_rate,
                "confidence_accuracy": row.confidence_accuracy,
                "reliability_score": row.reliability_score,
            }
            for row in rows
        ]

    def _clamp(self, value: float) -> float:
        return max(0.0, min(1.0, float(value)))
