from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from agents.chief_of_staff import ChiefOfStaffAgent
from agents.jarvis_agent import JarvisAgent
from api.dependencies import get_db
from engines.decision_intelligence_engine import DecisionIntelligenceEngine
from engines.forecast_engine import ForecastEngine
from engines.confidence_calibration_engine import ConfidenceCalibrationEngine
from engines.outcome_validation_engine import OutcomeValidationEngine
from engines.prediction_tracking_engine import PredictionTrackingEngine
from engines.regime_detection_engine import RegimeDetectionEngine
from engines.historical_pattern_engine import HistoricalPatternEngine
from engines.portfolio_intelligence_engine import PortfolioIntelligenceEngine
from engines.trend_detection_engine import TrendDetectionEngine
from graph.graph_builder import GraphBuilder
from graph.graph_queries import GraphQueryService
from graph.neo4j_client import Neo4jUnavailableError
from memory.memory_models import MemoryRecord, MemoryType
from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from models.capital_flow import CapitalFlowSignal
from models.entity import EventImpact
from models.event import MarketEvent
from models.pattern import HistoricalEventOccurrence, HistoricalEventPattern
from models.portfolio import Portfolio, PortfolioHolding
from models.theme import Theme
from services.executive_briefing_service import ExecutiveBriefingService
from services.report_generator import ReportGenerator
from knowledge.knowledge_repository import KnowledgeRepository
from monitoring.watchtower_engine import WatchtowerEngine
from research.mission_executor import MissionExecutor
from research.mission_manager import MissionManager
from websocket.intelligence_stream import intelligence_stream_manager
from websocket.market_stream import market_stream_manager

router = APIRouter()


class JarvisQuestion(BaseModel):
    question: str
    portfolio_id: int | None = None
    entity_id: int | None = None


class DecisionRequest(BaseModel):
    current_event: dict
    impact_analysis: dict
    historical_patterns: list[dict] = []
    portfolio_exposure: dict = {}
    market_regime: str | None = None


class ForecastRequest(BaseModel):
    forecast: str
    signals: dict[str, float]

class PredictionCreateRequest(BaseModel):
    prediction_type: str
    prediction_text: str
    confidence: float
    event_id: str | None = None
    predicted_by: str = "Jarvis"
    horizon_days: int = 30


class PredictionResolveRequest(BaseModel):
    actual_outcome: str
    outcome_value: float | None = None
    evidence: str | None = None
    accuracy_score: float | None = None


class WatchItemRequest(BaseModel):
    item_type: str
    name: str
    threshold: float = 70.0


class MissionCreateRequest(BaseModel):
    mission_title: str
    objective: str
    assigned_agents: list[str] | None = None


class KnowledgeCreateRequest(BaseModel):
    object_type: str
    subject: str
    content: str
    source_type: str
    source_id: str | None = None
    confidence: float = 0.5

@router.get("/events/high-impact")
async def get_high_impact_events(limit: int = 10, db: Session = Depends(get_db)):
    events = db.query(MarketEvent).order_by(MarketEvent.timestamp.desc()).limit(limit).all()
    return [{"id": event.event_id, "type": event.event_type, "title": event.title, "date": event.timestamp} for event in events]


@router.get("/themes")
async def get_themes(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Theme)
    if status:
        query = query.filter(Theme.status == status)
    themes = query.order_by(Theme.strength_score.desc()).limit(20).all()
    return [{"id": theme.theme_id, "name": theme.theme_name, "status": theme.status, "score": theme.strength_score} for theme in themes]


@router.get("/watchlist-impacts")
async def get_watchlist_impacts(db: Session = Depends(get_db)):
    impacts = db.query(EventImpact).order_by(EventImpact.id.desc()).limit(10).all()
    return [{"event_id": impact.event_id, "entity_id": impact.entity_id, "level": impact.impact_level, "score": impact.impact_score} for impact in impacts]


@router.get("/capital-flows")
async def get_capital_flows(db: Session = Depends(get_db)):
    flows = db.query(CapitalFlowSignal).order_by(CapitalFlowSignal.timestamp.desc()).limit(5).all()
    return [{"type": flow.flow_type, "direction": flow.signal_direction, "confidence": flow.confidence} for flow in flows]


@router.get("/market-summary")
async def get_market_summary(db: Session = Depends(get_db)):
    return {"status": "online", "total_events": db.query(MarketEvent).count(), "total_themes": db.query(Theme).count()}


@router.post("/graph/sync")
async def sync_graph(db: Session = Depends(get_db)):
    try:
        return GraphBuilder().sync_all(db)
    except Neo4jUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/graph/sync/event/{event_id}")
async def sync_event_graph(event_id: str, db: Session = Depends(get_db)):
    try:
        GraphBuilder().sync_event(db, event_id)
        return {"event_id": event_id, "status": "synced"}
    except Neo4jUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/graph/entity/{entity_id}")
async def get_entity_graph(entity_id: int, depth: int = 2):
    try:
        return GraphQueryService().get_entity_context(entity_id=entity_id, depth=depth)
    except Neo4jUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/graph/impact-paths")
async def get_impact_paths(source_entity_id: int, target_entity_id: int | None = None, max_depth: int = 4):
    try:
        return GraphQueryService().get_impact_paths(source_entity_id, target_entity_id, max_depth)
    except Neo4jUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/graph/related/{entity_id}")
async def get_related_entities(entity_id: int, relationship_type: str | None = None, limit: int = 25):
    try:
        return GraphQueryService().get_related_entities(entity_id, relationship_type, limit)
    except Neo4jUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/graph/event/{event_id}")
async def get_event_graph(event_id: str, db: Session = Depends(get_db)):
    impacts = db.query(EventImpact).filter(EventImpact.event_id == event_id).order_by(EventImpact.impact_order.asc()).all()
    return [{"entity_id": impact.entity_id, "impact_order": impact.impact_order, "impact_mechanism": impact.impact_mechanism, "relationship_path": impact.relationship_path, "confidence_score": impact.confidence_score} for impact in impacts]


@router.get("/graph/theme/{theme_id}")
async def get_theme_graph(theme_id: str, db: Session = Depends(get_db)):
    theme = db.query(Theme).filter(Theme.theme_id == theme_id).first()
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")
    events = db.query(MarketEvent).filter(MarketEvent.description.ilike(f"%{theme.theme_name}%")).order_by(MarketEvent.timestamp.desc()).limit(20).all()
    return {"theme": theme.theme_name, "events": [{"event_id": event.event_id, "title": event.title} for event in events]}


@router.post("/memory")
async def upsert_memory(record: MemoryRecord):
    try:
        MemoryService().upsert(record)
        return {"id": record.id, "status": "stored"}
    except MemoryStoreUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/memory/search")
async def search_memory(query: str, memory_type: MemoryType | None = None, entity_id: int | None = None, portfolio_id: int | None = None, limit: int = 10):
    try:
        results = MemoryService().search(query=query, memory_type=memory_type, entity_id=entity_id, portfolio_id=portfolio_id, limit=limit)
        return [result.model_dump(mode="json") for result in results]
    except MemoryStoreUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/memory/similar-events")
async def similar_events(query: str, limit: int = 10):
    try:
        results = MemoryService().search(query=query, memory_type=MemoryType.EVENT, limit=limit)
        return [result.model_dump(mode="json") for result in results]
    except MemoryStoreUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/memory/context")
async def memory_context(query: str, portfolio_id: int | None = None, entity_id: int | None = None, limit: int = 10):
    try:
        results = MemoryService().search(query=query, portfolio_id=portfolio_id, entity_id=entity_id, limit=limit)
        return {"query": query, "context": [result.model_dump(mode="json") for result in results]}
    except MemoryStoreUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/jarvis/ask")
async def ask_jarvis(payload: JarvisQuestion, db: Session = Depends(get_db)):
    return JarvisAgent().answer(db, payload.question, portfolio_id=payload.portfolio_id, entity_id=payload.entity_id)


@router.post("/agents/investigate")
async def investigate_event(event: dict):
    return ChiefOfStaffAgent().coordinate(event)


@router.post("/decision/evaluate")
async def evaluate_decision(payload: DecisionRequest):
    return DecisionIntelligenceEngine().evaluate(
        payload.current_event,
        payload.impact_analysis,
        payload.historical_patterns,
        payload.portfolio_exposure,
        payload.market_regime,
    )


@router.get("/briefings/daily")
async def daily_briefing(portfolio_id: int | None = None, format: str = "json", db: Session = Depends(get_db)):
    service = ExecutiveBriefingService()
    briefing = service.generate_daily_briefing(db, portfolio_id=portfolio_id)
    if format == "markdown":
        return PlainTextResponse(service.to_markdown(briefing), media_type="text/markdown")
    return briefing


@router.post("/forecast")
async def forecast(payload: ForecastRequest):
    return ForecastEngine().forecast_named_event(payload.forecast, payload.signals)


@router.get("/trends/news-velocity")
async def news_velocity(event_type: str, db: Session = Depends(get_db)):
    return TrendDetectionEngine().detect_news_velocity(db, event_type)


@router.get("/patterns")
async def get_patterns(limit: int = 20, db: Session = Depends(get_db)):
    patterns = db.query(HistoricalEventPattern).order_by(HistoricalEventPattern.occurrence_count.desc()).limit(limit).all()
    return [{"id": pattern.id, "event_type": pattern.event_type, "theme_name": pattern.theme_name, "pattern_signature": pattern.pattern_signature, "occurrence_count": pattern.occurrence_count, "avg_impact_score": pattern.avg_impact_score, "success_rate": pattern.success_rate, "first_seen": pattern.first_seen, "last_seen": pattern.last_seen} for pattern in patterns]


@router.get("/patterns/{pattern_id}")
async def get_pattern_detail(pattern_id: int, db: Session = Depends(get_db)):
    pattern = db.query(HistoricalEventPattern).filter(HistoricalEventPattern.id == pattern_id).first()
    if not pattern:
        raise HTTPException(status_code=404, detail="Pattern not found")
    occurrences = db.query(HistoricalEventOccurrence).filter(HistoricalEventOccurrence.pattern_id == pattern_id).order_by(HistoricalEventOccurrence.event_date.desc()).all()
    return {
        "id": pattern.id,
        "event_type": pattern.event_type,
        "theme_name": pattern.theme_name,
        "occurrence_count": pattern.occurrence_count,
        "avg_impact_score": pattern.avg_impact_score,
        "success_rate": pattern.success_rate,
        "first_seen": pattern.first_seen,
        "last_seen": pattern.last_seen,
        "occurrences": [{"event_id": occ.event_id, "event_date": occ.event_date, "market_regime": occ.market_regime, "outcome_summary": occ.outcome_summary, "confidence_score": occ.confidence_score} for occ in occurrences],
    }


@router.get("/events/{event_id}/historical-context")
async def get_historical_context(event_id: str, db: Session = Depends(get_db)):
    event = db.query(MarketEvent).filter(MarketEvent.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"event_id": event_id, "event_type": event.event_type, "event_title": event.title, **HistoricalPatternEngine().find_similar_events(db, event_id)}


@router.get("/portfolio/{portfolio_id}")
async def get_portfolio(portfolio_id: int, db: Session = Depends(get_db)):
    portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.portfolio_id == portfolio_id).all()
    return {"id": portfolio.id, "name": portfolio.name, "owner": portfolio.owner, "created_at": portfolio.created_at, "holdings": [{"id": holding.id, "ticker": holding.ticker, "entity_id": holding.entity_id, "weight": holding.weight, "entry_date": holding.entry_date} for holding in holdings]}


@router.get("/portfolio/{portfolio_id}/impacts")
async def get_portfolio_impacts(portfolio_id: int, event_id: str | None = None, db: Session = Depends(get_db)):
    result = PortfolioIntelligenceEngine().evaluate_portfolio(db, portfolio_id, [event_id] if event_id else None)
    if not result:
        raise HTTPException(status_code=404, detail="Portfolio not found or has no holdings")
    return result


@router.get("/portfolio/{portfolio_id}/daily-summary")
async def get_portfolio_daily_summary(portfolio_id: int, format: str = "json", db: Session = Depends(get_db)):
    summary = PortfolioIntelligenceEngine().get_daily_summary(db, portfolio_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    if format == "text":
        return {"report": ReportGenerator().generate_portfolio_impact_summary(summary)}
    return summary


@router.get("/accuracy")
async def get_accuracy(db: Session = Depends(get_db)):
    return OutcomeValidationEngine().accuracy_summary(db)


@router.get("/predictions")
async def get_predictions(resolved: bool | None = None, limit: int = 100, db: Session = Depends(get_db)):
    engine = PredictionTrackingEngine()
    return [engine.serialize_prediction(prediction) for prediction in engine.list_predictions(db, resolved=resolved, limit=limit)]


@router.post("/predictions")
async def create_prediction(payload: PredictionCreateRequest, db: Session = Depends(get_db)):
    prediction = PredictionTrackingEngine().create_prediction(
        db,
        prediction_type=payload.prediction_type,
        prediction_text=payload.prediction_text,
        confidence=payload.confidence,
        event_id=payload.event_id,
        predicted_by=payload.predicted_by,
        horizon_days=payload.horizon_days,
    )
    return PredictionTrackingEngine().serialize_prediction(prediction)


@router.post("/predictions/{prediction_id}/resolve")
async def resolve_prediction(prediction_id: int, payload: PredictionResolveRequest, db: Session = Depends(get_db)):
    try:
        result = OutcomeValidationEngine().resolve_prediction(
            db,
            prediction_id=prediction_id,
            actual_outcome=payload.actual_outcome,
            outcome_value=payload.outcome_value,
            evidence=payload.evidence,
            accuracy_score=payload.accuracy_score,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/reliability")
async def get_reliability(db: Session = Depends(get_db)):
    return {"agents": ConfidenceCalibrationEngine().reliability_ranking(db), "accuracy": OutcomeValidationEngine().accuracy_summary(db)}


@router.get("/regimes")
async def get_regimes(limit: int = 50, db: Session = Depends(get_db)):
    return RegimeDetectionEngine().list_regimes(db, limit=limit)


@router.post("/regimes/detect")
async def detect_regime(db: Session = Depends(get_db)):
    regime = RegimeDetectionEngine().persist_current_regime(db)
    return RegimeDetectionEngine().serialize(regime)


@router.get("/watchtower")
async def get_watchtower(db: Session = Depends(get_db)):
    return WatchtowerEngine().dashboard(db)


@router.post("/watchtower/items")
async def add_watch_item(payload: WatchItemRequest, db: Session = Depends(get_db)):
    item = WatchtowerEngine().add_watch_item(db, payload.item_type, payload.name, payload.threshold)
    return {"id": item.id, "item_type": item.item_type, "name": item.name, "threshold": item.threshold, "active": item.active}


@router.post("/watchtower/run")
async def run_watchtower(db: Session = Depends(get_db)):
    return WatchtowerEngine().run_cycle(db)


@router.post("/research/missions")
async def create_research_mission(payload: MissionCreateRequest, db: Session = Depends(get_db)):
    mission = MissionManager().create_mission(db, payload.mission_title, payload.objective, payload.assigned_agents)
    return MissionManager().serialize(mission)


@router.get("/research/missions")
async def get_research_missions(db: Session = Depends(get_db)):
    return MissionManager().open_missions(db)


@router.post("/research/missions/{mission_id}/execute")
async def execute_research_mission(mission_id: int, db: Session = Depends(get_db)):
    try:
        return MissionExecutor().execute(db, mission_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/knowledge")
async def create_knowledge(payload: KnowledgeCreateRequest, db: Session = Depends(get_db)):
    obj = KnowledgeRepository().store_object(
        db,
        object_type=payload.object_type,
        subject=payload.subject,
        content=payload.content,
        source_type=payload.source_type,
        source_id=payload.source_id,
        confidence=payload.confidence,
    )
    return KnowledgeRepository().serialize(obj)


@router.get("/knowledge")
async def get_knowledge(subject: str | None = None, object_type: str | None = None, limit: int = 50, db: Session = Depends(get_db)):
    return KnowledgeRepository().search(db, subject=subject, object_type=object_type, limit=limit)


@router.get("/chief-of-staff/priorities")
async def get_chief_of_staff_priorities(db: Session = Depends(get_db)):
    return ChiefOfStaffAgent().executive_priority_list(db)

@router.websocket("/ws/intelligence")
async def intelligence_stream(websocket: WebSocket):
    await intelligence_stream_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        intelligence_stream_manager.disconnect(websocket)


@router.websocket("/ws/market")
async def market_stream(websocket: WebSocket):
    await market_stream_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        market_stream_manager.disconnect(websocket)




