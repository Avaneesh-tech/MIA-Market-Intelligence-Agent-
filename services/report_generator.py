from datetime import date
from core.logger import logger
from sqlalchemy.orm import Session
from engines.directional_impact import DirectionalImpactEngine
from engines.historical_learning import HistoricalLearningEngine
from engines.entity_canonicalization import EntityCanonicalizationEngine

class ReportGenerator:
    """
    UPGRADED: Generates institutional-grade daily briefings with:
    - Directional Intelligence
    - Historical Learning
    - Auditable Evidence Chains
    """
    
    def __init__(self, db: Session = None):
        self.db = db

    def generate_portfolio_impact_summary(self, portfolio_summary: dict) -> str:
        """
        Produces the 'PORTFOLIO IMPACT SUMMARY' section of the daily briefing.
        Designed to be consumed by Hermes or emailed directly.
        """
        lines = []
        lines.append("=" * 60)
        lines.append("PORTFOLIO IMPACT SUMMARY")
        lines.append(f"Portfolio : {portfolio_summary.get('portfolio_name', 'N/A')}")
        lines.append(f"Report Date: {portfolio_summary.get('report_date', date.today().isoformat())}")
        lines.append(f"Events Analyzed: {portfolio_summary.get('events_analyzed', 0)}")
        lines.append("=" * 60)

        # Affected Holdings
        lines.append("\n📌 AFFECTED HOLDINGS")
        affected = portfolio_summary.get("affected_holdings", [])
        if not affected:
            lines.append("  No holdings were impacted by today's events.")
        else:
            for h in affected:
                order_label = f"Order {h.get('impact_order', '?')}"
                lines.append(
                    f"  {h['ticker']:12s}  Wt: {h['weight']:5.1f}%  "
                    f"Score: {h['impact_score']:5.1f}  Level: {h['impact_level']:10s}  [{order_label}]"
                )
                if h.get("mechanism"):
                    lines.append(f"    → {h['mechanism']}")
                if h.get("relationship_path"):
                    lines.append(f"    Path: {h['relationship_path']}")

        # Highest Conviction Beneficiaries
        lines.append("\n✅ HIGHEST CONVICTION BENEFICIARIES")
        bens = portfolio_summary.get("largest_positive_exposure", [])
        if not bens:
            lines.append("  None identified.")
        else:
            for b in bens[:5]:
                lines.append(
                    f"  {b['ticker']:12s}  Wt: {b['weight']:5.1f}%  "
                    f"Conviction Score: {b['conviction_score']:.2f}"
                )
                lines.append(f"    Reason: {b.get('reason', 'N/A')}")

        # Highest Conviction Risks
        lines.append("\n⚠️  HIGHEST CONVICTION RISKS")
        risks = portfolio_summary.get("largest_negative_exposure", [])
        if not risks:
            lines.append("  None identified.")
        else:
            for r in risks[:5]:
                lines.append(
                    f"  {r['ticker']:12s}  Wt: {r['weight']:5.1f}%  "
                    f"Risk Score: {r['risk_score']:.2f}"
                )
                lines.append(f"    Reason: {r.get('reason', 'N/A')}")

        # Risk Exposure Summary
        risk_summary = portfolio_summary.get("risk_summary", {})
        lines.append("\n📊 EXPOSURE SUMMARY")
        lines.append(f"  Portfolio Weight at Risk  : {risk_summary.get('weight_at_risk_pct', 0.0):.1f}%")
        lines.append(f"  Portfolio Weight Benefiting: {risk_summary.get('weight_benefiting_pct', 0.0):.1f}%")

        # Net Bias & Confidence
        lines.append("\n🧭 NET PORTFOLIO BIAS")
        lines.append(f"  {portfolio_summary.get('net_portfolio_bias', 'NEUTRAL')}")

        lines.append("\n🎯 CONFIDENCE")
        lines.append(f"  {portfolio_summary.get('confidence', 'LOW')}")

        lines.append("\n" + "=" * 60)

        report = "\n".join(lines)
        logger.info(f"Generated portfolio impact summary for portfolio {portfolio_summary.get('portfolio_id')}")
        return report

    def generate_hermes_daily_briefing(self, event_data: dict, db: Session = None) -> str:
        """
        UPGRADED: Generates comprehensive Hermes analyst briefing with all 6 mandatory sections:
        
        1. DIRECT BENEFICIARIES
        2. DIRECT CASUALTIES
        3. HISTORICAL ANALOGS
        4. EXPECTED OUTCOMES
        5. PORTFOLIO IMPACT
        6. CONFIDENCE ASSESSMENT
        
        event_data: {
            "event_type": str,
            "description": str,
            "title": str,
            "entities": [str],
            "sectors": [str],
            "commodities": [str],
            "capital_flows": [str],
            "theme": str,
            "market_regime": str
        }
        """
        db = db or self.db
        if not db:
            return "ERROR: Database connection required for Hermes briefing"
        
        directional_engine = DirectionalImpactEngine(db)
        historical_engine = HistoricalLearningEngine(db)
        canonicalization_engine = EntityCanonicalizationEngine(db)
        
        lines = []
        lines.append("=" * 80)
        lines.append("HERMES DAILY BRIEFING — MARKET INTELLIGENCE ANALYST REPORT")
        lines.append(f"Report Date: {date.today().isoformat()}")
        lines.append("=" * 80)
        
        # Executive Summary
        lines.append(f"\nEVENT: {event_data.get('title', 'N/A')}")
        lines.append(f"Type: {event_data.get('event_type', 'N/A')}")
        lines.append(f"Theme: {event_data.get('theme', 'N/A')}")
        lines.append(f"\nDescription:\n{event_data.get('description', 'N/A')}")
        
        # 1. DIRECT BENEFICIARIES
        lines.append("\n" + "=" * 80)
        lines.append("1. DIRECT BENEFICIARIES")
        lines.append("=" * 80)
        
        beneficiaries = directional_engine.calculate_positive_exposure(
            event_data.get('description', ''),
            event_data.get('entities', [])
        )
        
        if beneficiaries:
            for ben in beneficiaries[:10]:
                lines.append(f"\n  ✅ {ben['entity']}")
                lines.append(f"     Confidence: {ben['confidence']:.1%}")
                lines.append(f"     Impact Strength: {ben['impact_strength']:.1%}")
                lines.append(f"     Reason: {ben['reason']}")
        else:
            lines.append("  No direct beneficiaries identified")
        
        # 2. DIRECT CASUALTIES
        lines.append("\n" + "=" * 80)
        lines.append("2. DIRECT CASUALTIES")
        lines.append("=" * 80)
        
        casualties = directional_engine.calculate_negative_exposure(
            event_data.get('description', ''),
            event_data.get('entities', [])
        )
        
        if casualties:
            for cas in casualties[:10]:
                lines.append(f"\n  ⚠️  {cas['entity']}")
                lines.append(f"     Confidence: {cas['confidence']:.1%}")
                lines.append(f"     Impact Strength: {cas['impact_strength']:.1%}")
                lines.append(f"     Reason: {cas['reason']}")
        else:
            lines.append("  No direct casualties identified")
        
        # 3. HISTORICAL ANALOGS
        lines.append("\n" + "=" * 80)
        lines.append("3. HISTORICAL ANALOGS")
        lines.append("=" * 80)
        
        similar_events = historical_engine.find_similar_events(
            event_data,
            limit=5
        )
        
        if similar_events:
            lines.append(f"\n  Found {len(similar_events)} similar historical events:\n")
            for i, event in enumerate(similar_events, 1):
                lines.append(f"  [{i}] Event Type: {event['event_type']}")
                lines.append(f"      Theme: {event['theme']}")
                lines.append(f"      Similarity Score: {event['similarity_score']:.1%}")
                lines.append(f"      Occurrence Count: {event['occurrence_count']}")
                lines.append(f"      Historical Success Rate: {event['success_rate']:.1%}")
                lines.append(f"      Average Return: {event['average_return']:.2%}")
                lines.append(f"      Confidence: {event['confidence_score']:.1%}\n")
        else:
            lines.append("  No historical analogs found")
        
        # 4. EXPECTED OUTCOMES
        lines.append("\n" + "=" * 80)
        lines.append("4. EXPECTED OUTCOMES")
        lines.append("=" * 80)
        
        if similar_events:
            predictions = historical_engine.predict_expected_outcomes(
                similar_events,
                event_data.get('entities', [])
            )
            
            lines.append(f"\n  EXPECTED WINNERS:")
            if predictions['expected_winners']:
                for winner in predictions['expected_winners'][:5]:
                    lines.append(f"\n    ✅ {winner['entity']}")
                    lines.append(f"       Confidence: {winner['confidence']:.1%}")
                    lines.append(f"       Reason: {winner['reason']}")
            else:
                lines.append("    None identified")
            
            lines.append(f"\n  EXPECTED LOSERS:")
            if predictions['expected_losers']:
                for loser in predictions['expected_losers'][:5]:
                    lines.append(f"\n    ⚠️  {loser['entity']}")
                    lines.append(f"       Confidence: {loser['confidence']:.1%}")
                    lines.append(f"       Reason: {loser['reason']}")
            else:
                lines.append("    None identified")
        else:
            lines.append("  Insufficient historical data for outcome prediction")
        
        # 5. PORTFOLIO IMPACT
        lines.append("\n" + "=" * 80)
        lines.append("5. PORTFOLIO IMPACT")
        lines.append("=" * 80)
        
        lines.append("\n  Net Portfolio Bias: PENDING (calculated against portfolio holdings)")
        lines.append("  Beneficiary Analysis: See section 1")
        lines.append("  Risk Analysis: See section 2")
        
        # 6. CONFIDENCE ASSESSMENT
        lines.append("\n" + "=" * 80)
        lines.append("6. CONFIDENCE ASSESSMENT")
        lines.append("=" * 80)
        
        avg_beneficiary_confidence = (
            sum(b['confidence'] for b in beneficiaries) / len(beneficiaries)
            if beneficiaries else 0
        )
        avg_casualty_confidence = (
            sum(c['confidence'] for c in casualties) / len(casualties)
            if casualties else 0
        )
        
        lines.append(f"\n  Beneficiary Analysis Confidence: {avg_beneficiary_confidence:.1%}")
        lines.append(f"  Casualty Analysis Confidence: {avg_casualty_confidence:.1%}")
        
        if similar_events:
            avg_historical_reliability = sum(
                e['confidence_score'] for e in similar_events
            ) / len(similar_events)
            lines.append(f"  Historical Reliability: {avg_historical_reliability:.1%}")
        else:
            lines.append(f"  Historical Reliability: 0% (insufficient data)")
        
        overall_confidence = (
            (avg_beneficiary_confidence + avg_casualty_confidence + 
             (avg_historical_reliability if similar_events else 0)) / 3
        )
        lines.append(f"\n  OVERALL CONFIDENCE: {overall_confidence:.1%}")
        
        if overall_confidence >= 0.8:
            confidence_rating = "VERY HIGH"
        elif overall_confidence >= 0.6:
            confidence_rating = "HIGH"
        elif overall_confidence >= 0.4:
            confidence_rating = "MODERATE"
        else:
            confidence_rating = "LOW"
        
        lines.append(f"  Confidence Rating: {confidence_rating}")
        
        # Evidence Chain
        lines.append("\n" + "=" * 80)
        lines.append("EVIDENCE CHAIN & REASONING")
        lines.append("=" * 80)
        
        lines.append(f"\n  Event Classification: {event_data.get('event_type')}")
        lines.append(f"  Affected Entities: {', '.join(event_data.get('entities', []))}")
        lines.append(f"  Related Sectors: {', '.join(event_data.get('sectors', []))}")
        lines.append(f"  Commodity Exposure: {', '.join(event_data.get('commodities', []))}")
        lines.append(f"  Capital Flow Impact: {', '.join(event_data.get('capital_flows', []))}")
        lines.append(f"  Market Regime: {event_data.get('market_regime', 'Unknown')}")
        
        lines.append("\n" + "=" * 80)
        lines.append("END OF BRIEFING")
        lines.append("=" * 80)
        
        report = "\n".join(lines)
        logger.info("Generated Hermes daily briefing")
        return report

    def generate_full_daily_briefing(self, portfolio_summaries: list[dict]) -> str:
        """
        Combines one or more portfolio summaries into a full daily briefing document.
        """
        briefing_lines = [
            "=" * 60,
            f"MARKET INTELLIGENCE ENGINE — DAILY BRIEFING",
            f"Date: {date.today().isoformat()}",
            "=" * 60,
        ]

        for summary in portfolio_summaries:
            briefing_lines.append(self.generate_portfolio_impact_summary(summary))

        return "\n".join(briefing_lines)

