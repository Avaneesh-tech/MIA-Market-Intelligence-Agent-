from sqlalchemy.orm import Session
from sqlalchemy import func
from models.portfolio import Portfolio, PortfolioHolding
from models.entity import Entity, EventImpact
from models.event import MarketEvent
from models.watchlist import Watchlist, WatchlistCompany
from core.database import SessionLocal
from core.logger import logger
from datetime import datetime, timezone, date
from engines.directional_impact import DirectionalImpactEngine
from engines.historical_learning import HistoricalLearningEngine
from engines.entity_canonicalization import EntityCanonicalizationEngine

class PortfolioIntelligenceEngine:

    def evaluate_portfolio(self, db: Session, portfolio_id: int, event_ids: list[str] = None) -> dict:
        """
        Core method. Evaluates a portfolio against recent market events.
        If event_ids is provided, evaluates against those specific events.
        Otherwise evaluates against ALL events with any impact on portfolio holdings.
        """
        portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()
        if not portfolio:
            return {}

        holdings = db.query(PortfolioHolding).filter(PortfolioHolding.portfolio_id == portfolio_id).all()
        if not holdings:
            return {"message": f"Portfolio '{portfolio.name}' has no holdings."}

        holding_entity_ids = [h.entity_id for h in holdings]
        holding_map = {h.entity_id: h for h in holdings}  # entity_id â†’ holding

        # Find all EventImpacts for holdings in this portfolio
        query = db.query(EventImpact).filter(EventImpact.entity_id.in_(holding_entity_ids))
        if event_ids:
            query = query.filter(EventImpact.event_id.in_(event_ids))

        impacts = query.all()

        # Build per-holding impact data
        holding_impacts = {}  # entity_id â†’ list of impacts
        for imp in impacts:
            holding_impacts.setdefault(imp.entity_id, []).append(imp)

        beneficiaries = self.identify_beneficiaries(db, holding_impacts, holding_map)
        casualties = self.identify_casualties(db, holding_impacts, holding_map)
        net_bias = self.calculate_net_exposure(beneficiaries, casualties)
        risk_summary = self.calculate_risk_exposure(db, holding_impacts, holding_map)

        # Build affected holdings list
        affected_entity_ids = set(holding_impacts.keys())
        affected_holdings = []
        for eid in affected_entity_ids:
            entity = db.query(Entity).filter(Entity.id == eid).first()
            holding = holding_map[eid]
            best_impact = max(holding_impacts[eid], key=lambda x: x.impact_score)
            affected_holdings.append({
                "ticker": holding.ticker,
                "entity_name": entity.name if entity else "Unknown",
                "weight": holding.weight,
                "impact_order": best_impact.impact_order,
                "impact_score": best_impact.impact_score,
                "impact_level": best_impact.impact_level,
                "mechanism": best_impact.impact_mechanism,
                "relationship_path": best_impact.relationship_path,
            })

        affected_holdings.sort(key=lambda x: x["impact_score"], reverse=True)

        confidence = self._calculate_confidence(impacts)

        return {
            "portfolio_id": portfolio_id,
            "portfolio_name": portfolio.name,
            "total_holdings": len(holdings),
            "affected_holdings": affected_holdings,
            "largest_positive_exposure": [b for b in beneficiaries[:5]],
            "largest_negative_exposure": [c for c in casualties[:5]],
            "net_portfolio_bias": net_bias,
            "risk_summary": risk_summary,
            "confidence": confidence,
        }

    def identify_beneficiaries(self, db: Session, holding_impacts: dict, holding_map: dict) -> list:
        """Holdings with high-scoring DIRECT or COMMODITY_EXPOSED impacts where the event is positive."""
        results = []
        for entity_id, impacts in holding_impacts.items():
            best = max(impacts, key=lambda x: x.impact_score)
            # Heuristic: COMMODITY_EXPOSED with CRUDE_OIL_SHOCK â†’ producer benefits
            # For now, classify based on impact_type and score
            if best.impact_score >= 60 and best.impact_type == "DIRECT":
                entity = db.query(Entity).filter(Entity.id == entity_id).first()
                holding = holding_map[entity_id]
                results.append({
                    "ticker": holding.ticker,
                    "entity": entity.name if entity else "Unknown",
                    "weight": holding.weight,
                    "conviction_score": round(best.impact_score * holding.weight / 100, 2),
                    "reason": best.impact_mechanism,
                    "path": best.relationship_path,
                })
        results.sort(key=lambda x: x["conviction_score"], reverse=True)
        return results

    def identify_casualties(self, db: Session, holding_impacts: dict, holding_map: dict) -> list:
        """Holdings with significant INDIRECT impacts, indicating vulnerability."""
        results = []
        for entity_id, impacts in holding_impacts.items():
            # Indirect high-score impacts indicate cost-side exposure
            indirect = [i for i in impacts if i.impact_type == "INDIRECT" and i.impact_score >= 50]
            if indirect:
                best = max(indirect, key=lambda x: x.impact_score)
                entity = db.query(Entity).filter(Entity.id == entity_id).first()
                holding = holding_map[entity_id]
                results.append({
                    "ticker": holding.ticker,
                    "entity": entity.name if entity else "Unknown",
                    "weight": holding.weight,
                    "risk_score": round(best.impact_score * holding.weight / 100, 2),
                    "reason": best.impact_mechanism,
                    "path": best.relationship_path,
                })
        results.sort(key=lambda x: x["risk_score"], reverse=True)
        return results

    def calculate_net_exposure(self, beneficiaries: list, casualties: list) -> str:
        """Derive the overall portfolio tilt based on beneficiaries vs casualties."""
        total_positive = sum(b.get("conviction_score", 0) for b in beneficiaries)
        total_negative = sum(c.get("risk_score", 0) for c in casualties)

        if total_positive == 0 and total_negative == 0:
            return "NEUTRAL"

        ratio = total_positive / (total_positive + total_negative + 1e-9)
        if ratio >= 0.70:
            return "POSITIVE"
        elif ratio >= 0.55:
            return "MILD_POSITIVE"
        elif ratio >= 0.45:
            return "NEUTRAL"
        elif ratio >= 0.30:
            return "MILD_NEGATIVE"
        else:
            return "NEGATIVE"

    def calculate_risk_exposure(self, db: Session, holding_impacts: dict, holding_map: dict) -> dict:
        """Calculate total weighted risk and benefit exposure for the portfolio."""
        total_weight_at_risk = 0.0
        total_weight_benefiting = 0.0

        for entity_id, impacts in holding_impacts.items():
            holding = holding_map[entity_id]
            has_high_risk = any(i.impact_score > 60 and i.impact_type == "INDIRECT" for i in impacts)
            has_benefit = any(i.impact_score > 60 and i.impact_type == "DIRECT" for i in impacts)
            if has_high_risk:
                total_weight_at_risk += holding.weight
            if has_benefit:
                total_weight_benefiting += holding.weight

        return {
            "weight_at_risk_pct": round(total_weight_at_risk, 2),
            "weight_benefiting_pct": round(total_weight_benefiting, 2),
        }

    def _calculate_confidence(self, impacts: list) -> str:
        if not impacts:
            return "LOW"
        avg_conf = sum(i.confidence_score for i in impacts) / len(impacts)
        if avg_conf >= 0.8:
            return "HIGH"
        elif avg_conf >= 0.5:
            return "MEDIUM"
        return "LOW"

    def get_daily_summary(self, db: Session, portfolio_id: int) -> dict:
        """
        Evaluates portfolio against all events from today.
        Suitable for the 'What happened to my portfolio today?' question.
        UPGRADED: Includes directional intelligence and historical learning.
        """
        today_start = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)
        today_events = db.query(MarketEvent).filter(MarketEvent.timestamp >= today_start).all()
        event_ids = [e.event_id for e in today_events]

        result = self.evaluate_portfolio(db, portfolio_id, event_ids)
        
        # Enhance with directional intelligence
        directional_engine = DirectionalImpactEngine(db)
        portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id).first()
        holdings = db.query(PortfolioHolding).filter(PortfolioHolding.portfolio_id == portfolio_id).all()
        
        holding_analysis = []
        for holding in holdings:
            entity = db.query(Entity).filter(Entity.id == holding.entity_id).first()
            if entity:
                # Determine directional impact for each holding
                direction_result = directional_engine.determine_direction(
                    event_description="Today's market moves",
                    target_entity_name=entity.name,
                    relationship_type="event_impact"
                )
                
                if direction_result:
                    holding_analysis.append({
                        "ticker": holding.ticker,
                        "entity": entity.name,
                        "weight": holding.weight,
                        "impact_direction": direction_result["impact_direction"],
                        "confidence": direction_result["confidence"],
                        "reason": direction_result["reason"]
                    })
        
        result["holding_directional_analysis"] = holding_analysis
        result["report_date"] = date.today().isoformat()
        result["events_analyzed"] = len(event_ids)
        return result
    
    def evaluate_holding_with_intelligence(self, db: Session, holding_id: int) -> dict:
        """
        Enhanced evaluation of a single holding using:
        - Directional Intelligence
        - Historical Learning
        - Relationship Graph
        """
        holding = db.query(PortfolioHolding).filter(PortfolioHolding.id == holding_id).first()
        if not holding:
            return {}
        
        entity = db.query(Entity).filter(Entity.id == holding.entity_id).first()
        if not entity:
            return {}
        
        directional_engine = DirectionalImpactEngine(db)
        historical_engine = HistoricalLearningEngine(db)
        canonicalization_engine = EntityCanonicalizationEngine(db)
        
        # Canonicalize entity name
        canonical_name = canonicalization_engine.canonicalize_entity(entity.name) or entity.name
        
        # Get all directional relationships
        relationships = directional_engine.get_all_relationships_for_entity(canonical_name)
        
        # Analyze for beneficiaries and casualties
        beneficiaries = [r for r in relationships if r["impact_direction"] in ["POSITIVE", "DIRECT"]]
        casualties = [r for r in relationships if r["impact_direction"] in ["NEGATIVE", "INVERSE"]]
        
        # Historical analysis
        similar_events = historical_engine.find_similar_events({
            "event_type": "MARKET_MOVE",
            "entities": [canonical_name],
            "sectors": [entity.entity_type],
        })
        
        prediction = historical_engine.predict_expected_outcomes(
            similar_events,
            [canonical_name]
        )
        
        return {
            "ticker": holding.ticker,
            "entity": canonical_name,
            "portfolio_weight": holding.weight,
            "direct_exposure": {
                "beneficiary_of": beneficiaries,
                "casualty_of": casualties
            },
            "indirect_exposure": {
                "via_suppliers": [r for r in relationships if r["relationship_type"] == "SUPPLIER"],
                "via_customers": [r for r in relationships if r["relationship_type"] == "CUSTOMER"],
                "via_competitors": [r for r in relationships if r["relationship_type"] == "COMPETITOR"]
            },
            "historical_analysis": {
                "expected_winners": prediction["expected_winners"],
                "expected_losers": prediction["expected_losers"],
                "historical_reliability": prediction["historical_reliability"],
                "confidence": prediction["confidence"]
            }
        }

    def check_watchlist_and_portfolio(self, db: Session, event_id: str) -> dict:
        """
        Identify watchlists and portfolios impacted by an event after impact scoring.
        """
        impacted_entity_ids = db.query(EventImpact.entity_id).filter(
            EventImpact.event_id == event_id
        ).distinct().all()
        impacted_entity_ids = [row[0] for row in impacted_entity_ids]

        # Watchlist hits
        watchlist_hits = db.query(WatchlistCompany).filter(
            WatchlistCompany.entity_id.in_(impacted_entity_ids)
        ).all()

        # Portfolio hits
        portfolio_hits = db.query(PortfolioHolding).filter(
            PortfolioHolding.entity_id.in_(impacted_entity_ids)
        ).all()

        return {
            "event_id": event_id,
            "watchlist_hits": [{"entity_id": w.entity_id, "watchlist_id": w.watchlist_id} for w in watchlist_hits],
            "portfolio_hits": [{"ticker": p.ticker, "portfolio_id": p.portfolio_id, "weight": p.weight} for p in portfolio_hits],
        }

