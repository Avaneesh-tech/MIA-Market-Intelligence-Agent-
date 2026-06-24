from typing import Any

from sqlalchemy.orm import Session

from monitoring.alert_engine import AlertEngine
from monitoring.signal_detection_engine import SignalDetectionEngine
from models.learning import MonitoringWatchItem, WatchtowerAlert


class WatchtowerEngine:
    def __init__(self) -> None:
        self.signal_engine = SignalDetectionEngine()
        self.alert_engine = AlertEngine()

    def add_watch_item(self, db: Session, item_type: str, name: str, threshold: float = 70.0) -> MonitoringWatchItem:
        item = MonitoringWatchItem(item_type=item_type, name=name, threshold=threshold, active=True)
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    def run_cycle(self, db: Session) -> dict[str, Any]:
        items = db.query(MonitoringWatchItem).filter(MonitoringWatchItem.active == True).all()
        signals = []
        alerts = []
        for item in items:
            signal = self.signal_engine.detect_for_subject(db, item.name)
            signals.append(signal)
            alert = self.alert_engine.create_alert_if_needed(db, signal, threshold=float(item.threshold))
            if alert:
                alerts.append(self.alert_engine.serialize(alert))
        return {"watch_items": len(items), "signals": signals, "alerts": alerts}

    def dashboard(self, db: Session, limit: int = 50) -> dict[str, Any]:
        alerts = db.query(WatchtowerAlert).order_by(WatchtowerAlert.created_at.desc()).limit(limit).all()
        items = db.query(MonitoringWatchItem).filter(MonitoringWatchItem.active == True).all()
        return {
            "active_watch_items": [{"id": item.id, "item_type": item.item_type, "name": item.name, "threshold": item.threshold} for item in items],
            "recent_alerts": [self.alert_engine.serialize(alert) for alert in alerts],
        }
