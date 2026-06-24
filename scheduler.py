from apscheduler.schedulers.blocking import BlockingScheduler
from core.logger import setup_logging, logger
from collectors.nse_collector import NSECollector
from collectors.bse_collector import BSECollector
from collectors.reuters_collector import ReutersCollector, SEBICollector, RBICollector
from collectors.fii_dii_collector import FIIDIICollector, CommodityCollector, EarningsCollector
from engines.event_detection import EventDetectionEngine
from engines.entity_resolution import EntityResolutionEngine
from engines.impact_scoring import ImpactScoringEngine
from engines.theme_memory import ThemeMemoryEngine
from engines.historical_pattern_engine import HistoricalPatternEngine
from engines.portfolio_intelligence_engine import PortfolioIntelligenceEngine
from graph.graph_builder import GraphBuilder
from graph.neo4j_client import Neo4jUnavailableError
from memory.memory_models import MemoryRecord, MemoryType
from memory.memory_service import MemoryService, MemoryStoreUnavailableError
from core.database import SessionLocal
from models.event import MarketEvent
from models.portfolio import Portfolio

def run_collectors():
    logger.info("Running collectors cycle")
    
    # Production collectors with various data sources
    collectors = [
        NSECollector(),
        BSECollector(),
        ReutersCollector(),
        SEBICollector(),
        RBICollector(),
        FIIDIICollector(),
        CommodityCollector(),
        EarningsCollector()
    ]
    
    for collector in collectors:
        try:
            collector.process()
        except Exception as e:
            logger.error(f"Error in collector {collector.name}: {str(e)}")
    
    logger.info("Collectors cycle completed")

def run_intelligence_pipeline():
    """
    Full pipeline sequence:
    1. Event Detection (raw docs â†’ events)
    2. Entity Resolution + Graph Traversal (events â†’ impacts via relationship graph)
    3. Impact Scoring (calculate deterministic scores)
    4. Theme Memory (update active themes)
    5. Historical Pattern Matching (events with impact_score > 70)
    6. Portfolio + Watchlist check for every new event
    """
    logger.info("Running intelligence pipeline")
    EventDetectionEngine().process_new_documents()
    EntityResolutionEngine().process_unresolved_events()
    ImpactScoringEngine().process_impacts()

    db = SessionLocal()
    try:
        recent_events = db.query(MarketEvent).order_by(MarketEvent.created_at.desc()).limit(50).all()
        try:
            graph_builder = GraphBuilder()
            for event in recent_events:
                graph_builder.sync_event(db, event.event_id)
        except Neo4jUnavailableError as exc:
            logger.warning("Skipping Neo4j sync", error=str(exc))

        try:
            memory_service = MemoryService()
            for event in recent_events:
                memory_service.upsert(
                    MemoryRecord(
                        id=f"event:{event.event_id}",
                        memory_type=MemoryType.EVENT,
                        event_id=event.event_id,
                        text=f"{event.title}\n\n{event.description}",
                        metadata={"event_type": event.event_type, "source_url": event.source_url},
                    )
                )
        except MemoryStoreUnavailableError as exc:
            logger.warning("Skipping Qdrant memory sync", error=str(exc))
    finally:
        db.close()

    ThemeMemoryEngine().process_events()
    HistoricalPatternEngine().process_high_impact_events()

    # Step 6: Check portfolio + watchlist hits for all recent events
    portfolio_engine = PortfolioIntelligenceEngine()
    db = SessionLocal()
    try:
        recent_events = db.query(MarketEvent).order_by(MarketEvent.created_at.desc()).limit(50).all()
        for event in recent_events:
            hits = portfolio_engine.check_watchlist_and_portfolio(db, event.event_id)
            if hits["watchlist_hits"] or hits["portfolio_hits"]:
                logger.info(
                    "Event hit portfolio/watchlist",
                    event_id=event.event_id,
                    watchlist_hits=len(hits["watchlist_hits"]),
                    portfolio_hits=len(hits["portfolio_hits"]),
                )
    finally:
        db.close()

    logger.info("Intelligence pipeline completed")

def run_daily_portfolio_briefings():
    """Runs daily portfolio summaries for all portfolios. Triggered at market close."""
    logger.info("Running daily portfolio briefings")
    portfolio_engine = PortfolioIntelligenceEngine()
    db = SessionLocal()
    try:
        portfolios = db.query(Portfolio).all()
        for portfolio in portfolios:
            summary = portfolio_engine.get_daily_summary(db, portfolio.id)
            logger.info(
                "Daily portfolio summary generated",
                portfolio_id=portfolio.id,
                net_bias=summary.get("net_portfolio_bias"),
                confidence=summary.get("confidence"),
            )
    finally:
        db.close()
    logger.info("Daily portfolio briefings completed")

def main():
    setup_logging()
    logger.info("Starting APScheduler")
    
    scheduler = BlockingScheduler()
    
    # Collectors: every 15 minutes
    scheduler.add_job(run_collectors, 'interval', minutes=15, id='collectors')
    # Intelligence pipeline: every 30 minutes
    scheduler.add_job(run_intelligence_pipeline, 'interval', minutes=30, id='intelligence')
    # Daily portfolio briefings: every day at 15:45 IST (market close)
    scheduler.add_job(run_daily_portfolio_briefings, 'cron', hour=10, minute=15, id='daily_briefing')  # 15:45 IST = 10:15 UTC
    
    # Run immediately on startup
    run_collectors()
    run_intelligence_pipeline()
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

if __name__ == "__main__":
    main()


