from dataclasses import dataclass

from sqlalchemy.orm import Session

from agents.tools.analyze_risk import analyze_risk
from agents.tools.generate_report import generate_report
from agents.tools.search_events import search_events
from agents.tools.search_memory import search_memory
from agents.tools.search_portfolio import search_portfolio
from core.logger import logger
from graph.graph_queries import GraphQueryService
from memory.memory_models import MemoryType
from memory.memory_service import MemoryStoreUnavailableError
from models.entity import Entity


@dataclass(frozen=True)
class AgentIntent:
    needs_graph: bool = False
    needs_memory: bool = False
    needs_portfolio: bool = False
    needs_events: bool = True
    wants_report: bool = False


class JarvisAgent:
    def answer(self, db: Session, question: str, portfolio_id: int | None = None, entity_id: int | None = None) -> dict:
        intent = self.classify_intent(question, portfolio_id=portfolio_id, entity_id=entity_id)
        evidence: dict = {}

        if intent.needs_events:
            evidence["events"] = search_events(db, question, limit=5)

        if intent.needs_graph and entity_id is not None:
            try:
                evidence["graph"] = GraphQueryService().get_entity_context(entity_id=entity_id, depth=3)
            except Exception as exc:
                logger.warning("Jarvis graph retrieval failed", error=str(exc))
                evidence["graph_error"] = str(exc)

        if intent.needs_memory:
            try:
                memory_type = MemoryType.EVENT if "historical" in question.lower() or "similar" in question.lower() else None
                evidence["memory"] = search_memory(question, memory_type=memory_type, limit=5)
            except MemoryStoreUnavailableError as exc:
                evidence["memory_error"] = str(exc)

        if intent.needs_portfolio and portfolio_id is not None:
            evidence["portfolio"] = search_portfolio(db, portfolio_id=portfolio_id)
            evidence["risk"] = analyze_risk(
                evidence["portfolio"].get("largest_positive_exposure", []),
                evidence["portfolio"].get("largest_negative_exposure", []),
            )

        conclusion = self._reason(question, evidence)
        response = {
            "question": question,
            "intent": intent.__dict__,
            "answer": conclusion,
            "confidence": self._confidence(evidence),
            "evidence": evidence,
        }
        if intent.wants_report:
            response["report_markdown"] = generate_report(question, evidence, conclusion)
        return response

    def classify_intent(self, question: str, portfolio_id: int | None = None, entity_id: int | None = None) -> AgentIntent:
        lowered = question.lower()
        relationship_terms = ["causal", "chain", "second-order", "related", "depends", "benefit", "harm", "supplier"]
        memory_terms = ["historical", "analog", "similar", "resemble", "pattern", "before"]
        portfolio_terms = ["portfolio", "holding", "holdings", "exposure", "my positions"]
        report_terms = ["report", "brief", "briefing", "memo"]
        return AgentIntent(
            needs_graph=entity_id is not None or any(term in lowered for term in relationship_terms),
            needs_memory=any(term in lowered for term in memory_terms),
            needs_portfolio=portfolio_id is not None or any(term in lowered for term in portfolio_terms),
            needs_events=True,
            wants_report=any(term in lowered for term in report_terms),
        )

    def _reason(self, question: str, evidence: dict) -> str:
        event_count = len(evidence.get("events", []))
        memory_count = len(evidence.get("memory", [])) if isinstance(evidence.get("memory"), list) else 0
        portfolio = evidence.get("portfolio") or {}
        graph = evidence.get("graph") or {}

        parts = []
        if event_count:
            parts.append(f"I found {event_count} current intelligence items relevant to the question.")
        if graph:
            node_count = len(graph.get("nodes", []))
            relationship_count = len(graph.get("relationships", []))
            parts.append(f"The knowledge graph contributes {node_count} connected nodes and {relationship_count} relationships for causal context.")
        if memory_count:
            parts.append(f"Memory retrieval found {memory_count} historical or analytical analogs.")
        if portfolio:
            parts.append(
                "Portfolio analysis indicates "
                f"{portfolio.get('net_portfolio_bias', 'UNKNOWN')} net bias with "
                f"{portfolio.get('confidence', 'LOW')} confidence."
            )
        if evidence.get("risk"):
            parts.append(f"Risk level is {evidence['risk']['risk_level']} based on weighted positive and negative exposure.")
        if not parts:
            parts.append("I could not retrieve enough targeted evidence from available platform data; treat this as low confidence.")
        return " ".join(parts)

    def _confidence(self, evidence: dict) -> float:
        score = 0.25
        if evidence.get("events"):
            score += 0.2
        if evidence.get("graph"):
            score += 0.2
        if evidence.get("memory"):
            score += 0.2
        if evidence.get("portfolio"):
            score += 0.15
        if evidence.get("graph_error") or evidence.get("memory_error"):
            score -= 0.15
        return max(0.0, min(1.0, round(score, 2)))

    def resolve_entity_id(self, db: Session, entity_name: str) -> int | None:
        entity = db.query(Entity).filter(Entity.name.ilike(entity_name)).first()
        return int(entity.id) if entity else None


