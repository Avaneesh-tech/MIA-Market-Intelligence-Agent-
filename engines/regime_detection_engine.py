import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from models.capital_flow import CapitalFlowSignal
from models.entity import EventImpact
from models.event import MarketEvent
from models.learning import MarketRegime


class RegimeDetectionEngine:
    REGIMES = (
        "Inflation Regime",
        "Deflation Regime",
        "Risk-On",
        "Risk-Off",
        "Liquidity Expansion",
        "Liquidity Contraction",
        "Commodity Shock",
        "Geopolitical Stress",
        "Earnings Expansion",
        "Earnings Compression",
    )

    def detect_current_regime(self, db: Session, lookback_days: int = 14) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(days=lookback_days)
        events = db.query(MarketEvent).filter(MarketEvent.timestamp >= since).all()
        impacts = db.query(EventImpact).join(MarketEvent, EventImpact.event_id == MarketEvent.event_id).filter(MarketEvent.timestamp >= since).all()
        flows = db.query(CapitalFlowSignal).filter(CapitalFlowSignal.timestamp >= since).all()
        scores = {name: 0.0 for name in self.REGIMES}

        for event in events:
            text = f"{event.title} {event.description} {event.event_type}".lower()
            self._score_text(scores, text, float(event.confidence or 0.5))
        for impact in impacts:
            weight = float(impact.impact_score or 0.0) / 100.0
            if impact.impact_type == "DIRECT":
                scores["Risk-On"] += weight * 0.3
            if impact.impact_type == "INDIRECT":
                scores["Risk-Off"] += weight * 0.3
        for flow in flows:
            direction = (flow.signal_direction or "").lower()
            confidence = float(flow.confidence or 0.5)
            if "inflow" in direction or "positive" in direction:
                scores["Liquidity Expansion"] += confidence
                scores["Risk-On"] += confidence * 0.5
            if "outflow" in direction or "negative" in direction:
                scores["Liquidity Contraction"] += confidence
                scores["Risk-Off"] += confidence * 0.5

        regime_name, raw_score = max(scores.items(), key=lambda item: item[1])
        confidence = round(max(0.05, min(1.0, raw_score / max(1.0, len(events) * 0.6))), 3)
        return {"regime_name": regime_name, "confidence": confidence, "indicators": scores, "lookback_days": lookback_days}

    def persist_current_regime(self, db: Session, lookback_days: int = 14) -> MarketRegime:
        detected = self.detect_current_regime(db, lookback_days=lookback_days)
        active = db.query(MarketRegime).filter(MarketRegime.end_date.is_(None)).order_by(MarketRegime.start_date.desc()).first()
        now = datetime.now(timezone.utc)
        if active and active.regime_name == detected["regime_name"]:
            active.confidence = detected["confidence"]
            active.indicators = json.dumps(detected["indicators"])
            db.commit()
            db.refresh(active)
            return active
        if active:
            active.end_date = now
        regime = MarketRegime(
            regime_name=detected["regime_name"],
            start_date=now,
            confidence=detected["confidence"],
            indicators=json.dumps(detected["indicators"]),
        )
        db.add(regime)
        db.commit()
        db.refresh(regime)
        return regime

    def historical_regime_match(self, db: Session, regime_name: str) -> dict[str, Any]:
        matches = db.query(MarketRegime).filter(MarketRegime.regime_name == regime_name).all()
        if not matches:
            return {"regime_name": regime_name, "occurrences": 0, "regime_reliability": 0.0}
        reliability = sum(float(row.confidence) for row in matches) / len(matches)
        return {"regime_name": regime_name, "occurrences": len(matches), "regime_reliability": round(reliability, 3)}

    def list_regimes(self, db: Session, limit: int = 50) -> list[dict[str, Any]]:
        rows = db.query(MarketRegime).order_by(MarketRegime.start_date.desc()).limit(limit).all()
        return [self.serialize(row) for row in rows]

    def serialize(self, row: MarketRegime) -> dict[str, Any]:
        return {
            "id": row.id,
            "regime_name": row.regime_name,
            "start_date": row.start_date,
            "end_date": row.end_date,
            "confidence": row.confidence,
            "indicators": json.loads(row.indicators or "{}"),
        }

    def _score_text(self, scores: dict[str, float], text: str, weight: float) -> None:
        term_map = {
            "Inflation Regime": ("inflation", "cpi", "price pressure", "wpi"),
            "Deflation Regime": ("deflation", "disinflation", "demand slowdown"),
            "Risk-On": ("rally", "growth", "inflow", "risk appetite", "outperform"),
            "Risk-Off": ("selloff", "volatility", "risk-off", "flight to safety", "crisis"),
            "Liquidity Expansion": ("liquidity", "rate cut", "easing", "stimulus"),
            "Liquidity Contraction": ("rate hike", "tightening", "liquidity drain", "hawkish"),
            "Commodity Shock": ("crude", "oil", "commodity", "gas", "metals"),
            "Geopolitical Stress": ("war", "sanction", "border", "geopolitical", "conflict"),
            "Earnings Expansion": ("earnings beat", "margin expansion", "guidance raise"),
            "Earnings Compression": ("earnings miss", "margin pressure", "guidance cut"),
        }
        for regime, terms in term_map.items():
            scores[regime] += sum(weight for term in terms if term in text)
