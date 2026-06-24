from sqlalchemy.orm import Session
from models.learning import SourceReliability, Prediction
from models.event import MarketEvent
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SourceReliabilityEngine:
    def map_source_url(self, url: str) -> str:
        if not url:
            return "Custom"
        url_lower = url.lower()
        if "reuters" in url_lower:
            return "Reuters"
        elif "sebi" in url_lower:
            return "SEBI"
        elif "rbi" in url_lower:
            return "RBI"
        elif "nseindia" in url_lower or "nse" in url_lower:
            return "NSE"
        elif "bseindia" in url_lower or "bse" in url_lower:
            return "BSE"
        elif "economictimes" in url_lower or "indiatimes" in url_lower:
            return "ET"
        return "Custom"

    def record_signal(self, db: Session, url: str) -> None:
        """Called when a new event/signal is detected to increment the count."""
        try:
            source_name = self.map_source_url(url)
            row = db.query(SourceReliability).filter(SourceReliability.source_name == source_name).first()
            if not row:
                row = SourceReliability(source_name=source_name)
                db.add(row)
                db.flush()
            row.signal_count += 1
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error in record_signal: {str(e)}")

    def record_prediction_resolution(self, db: Session, prediction: Prediction, resolved_at: datetime, accuracy_score: float) -> None:
        """Called when a prediction resolves to update the source's prediction metrics."""
        try:
            if not prediction.event_id:
                return
            event = db.query(MarketEvent).filter(MarketEvent.event_id == prediction.event_id).first()
            if not event:
                return
            
            source_name = self.map_source_url(event.source_url)
            row = db.query(SourceReliability).filter(SourceReliability.source_name == source_name).first()
            if not row:
                row = SourceReliability(source_name=source_name)
                db.add(row)
                db.flush()
                
            previous_count = row.prediction_count
            row.prediction_count += 1
            
            # Update prediction accuracy (average accuracy score)
            row.prediction_accuracy = ((row.prediction_accuracy * previous_count) + accuracy_score) / row.prediction_count
            
            # Update signal accuracy (fraction of predictions that are successful, i.e., accuracy >= 0.6)
            is_success = 1.0 if accuracy_score >= 0.6 else 0.0
            row.signal_accuracy = ((row.signal_accuracy * previous_count) + is_success) / row.prediction_count
            
            # Update false alarm rate (fraction of predictions that failed, i.e., accuracy < 0.3)
            is_false_alarm = 1.0 if accuracy_score < 0.3 else 0.0
            row.false_alarm_rate = ((row.false_alarm_rate * previous_count) + is_false_alarm) / row.prediction_count
            
            # Update average lead time (time between event occurrence and prediction expected date or resolution date)
            event_ts = event.timestamp
            expected_res_ts = prediction.expected_resolution_date
            
            # Make timestamps naive if one is timezone-aware and other is naive to avoid TypeError
            if event_ts.tzinfo is not None and expected_res_ts.tzinfo is None:
                event_ts = event_ts.replace(tzinfo=None)
            elif event_ts.tzinfo is None and expected_res_ts.tzinfo is not None:
                expected_res_ts = expected_res_ts.replace(tzinfo=None)
                
            lead_time = (expected_res_ts - event_ts).total_seconds() / 3600.0  # in hours
            lead_time = max(0.0, lead_time)
            row.average_lead_time = ((row.average_lead_time * previous_count) + lead_time) / row.prediction_count
            
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error in record_prediction_resolution: {str(e)}")

    def get_reliability_ranking(self, db: Session) -> list[dict]:
        rows = db.query(SourceReliability).order_by(SourceReliability.prediction_accuracy.desc()).all()
        return [
            {
                "source": row.source_name,
                "signal_accuracy": round(row.signal_accuracy, 3),
                "prediction_accuracy": round(row.prediction_accuracy, 3),
                "false_alarm_rate": round(row.false_alarm_rate, 3),
                "average_lead_time": round(row.average_lead_time, 2),
                "signal_count": row.signal_count,
                "prediction_count": row.prediction_count
            }
            for row in rows
        ]
