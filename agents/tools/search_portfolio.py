from sqlalchemy.orm import Session

from engines.portfolio_intelligence_engine import PortfolioIntelligenceEngine


def search_portfolio(db: Session, portfolio_id: int, event_id: str | None = None) -> dict:
    event_ids = [event_id] if event_id else None
    return PortfolioIntelligenceEngine().evaluate_portfolio(db, portfolio_id=portfolio_id, event_ids=event_ids)
