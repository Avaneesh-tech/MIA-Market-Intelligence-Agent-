from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from engines.decision_intelligence_engine import DecisionIntelligenceEngine
from engines.portfolio_intelligence_engine import PortfolioIntelligenceEngine
from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from models.entity import EventImpact
from models.event import MarketEvent


class ExecutiveBriefingService:
    SECTIONS = [
        "Executive Summary",
        "Critical Events",
        "Beneficiaries",
        "Casualties",
        "Historical Analogs",
        "Portfolio Impact",
        "Risks",
        "Opportunities",
        "Confidence Assessment",
        "Recommended Actions",
    ]

    def generate_daily_briefing(self, db: Session, portfolio_id: int | None = None) -> dict[str, Any]:
        events = db.query(MarketEvent).order_by(MarketEvent.timestamp.desc()).limit(10).all()
        portfolio = PortfolioIntelligenceEngine().get_daily_summary(db, portfolio_id) if portfolio_id else {}
        top_impacts = db.query(EventImpact).order_by(EventImpact.impact_score.desc()).limit(20).all()
        impact_analysis = {
            "beneficiaries": [self._impact_payload(impact) for impact in top_impacts if impact.impact_type == "DIRECT"],
            "casualties": [self._impact_payload(impact) for impact in top_impacts if impact.impact_type == "INDIRECT"],
        }
        historical = self._historical_analogs(events)
        decision = DecisionIntelligenceEngine().evaluate(
            current_event=self._event_payload(events[0]) if events else {},
            impact_analysis=impact_analysis,
            historical_patterns=historical,
            portfolio_exposure=portfolio,
            market_regime="Active Market Intelligence Regime",
        )

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "sections": {
                "Executive Summary": self._summary(events, portfolio, decision),
                "Critical Events": [self._event_payload(event) for event in events[:5]],
                "Beneficiaries": decision["likely_winners"],
                "Casualties": decision["likely_losers"],
                "Historical Analogs": historical,
                "Portfolio Impact": portfolio,
                "Risks": {"risk_level": decision["risk_level"], "likely_losers": decision["likely_losers"][:3]},
                "Opportunities": decision["likely_winners"][:3],
                "Confidence Assessment": {"confidence": decision["confidence"]},
                "Recommended Actions": decision["recommended_actions"],
            },
        }

    def to_markdown(self, briefing: dict[str, Any]) -> str:
        lines = ["# Daily Intelligence Briefing", "", f"Generated: {briefing.get('generated_at')}", ""]
        sections = briefing.get("sections", {})
        for section in self.SECTIONS:
            lines.extend([f"## {section}", self._markdown_value(sections.get(section)), ""])
        return "\n".join(lines).strip() + "\n"

    def to_pdf(self, briefing: dict[str, Any], output_path: str | Path) -> Path:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except Exception as exc:
            raise RuntimeError("PDF generation requires reportlab") from exc

        path = Path(output_path)
        c = canvas.Canvas(str(path), pagesize=letter)
        _, height = letter
        y = height - 48
        for line in self.to_markdown(briefing).splitlines():
            if y < 48:
                c.showPage()
                y = height - 48
            c.drawString(48, y, line[:110])
            y -= 14
        c.save()
        return path

    def _historical_analogs(self, events: list[MarketEvent]) -> list[dict[str, Any]]:
        if not events:
            return []
        try:
            memories = MemoryService().search(events[0].title, limit=5)
            return [memory.model_dump(mode="json") for memory in memories]
        except MemoryStoreUnavailableError:
            return []

    def _summary(self, events: list[MarketEvent], portfolio: dict[str, Any], decision: dict[str, Any]) -> str:
        return (
            f"Tracked {len(events)} recent intelligence events. "
            f"Decision engine risk level is {decision['risk_level']} with confidence {decision['confidence']}. "
            f"Portfolio bias: {portfolio.get('net_portfolio_bias', 'not evaluated')}."
        )

    def _event_payload(self, event: MarketEvent) -> dict[str, Any]:
        return {
            "event_id": event.event_id,
            "title": event.title,
            "event_type": event.event_type,
            "timestamp": event.timestamp,
            "confidence": event.confidence,
        }

    def _impact_payload(self, impact: EventImpact) -> dict[str, Any]:
        return {
            "event_id": impact.event_id,
            "entity_id": impact.entity_id,
            "impact_type": impact.impact_type,
            "impact_level": impact.impact_level,
            "impact_score": impact.impact_score,
            "confidence_score": impact.confidence_score,
            "reasoning": impact.impact_mechanism,
        }

    def _markdown_value(self, value: Any) -> str:
        if value is None:
            return "No material findings."
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            if not value:
                return "No material findings."
            return "\n".join(f"- {item}" for item in value)
        return f"```json\n{value}\n```"
