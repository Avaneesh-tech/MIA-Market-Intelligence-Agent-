# PHASE 3 - PRODUCTION SYSTEM USAGE GUIDE

## Quick Start

### 1. Run Database Migrations

```bash
# Apply all migrations including PHASE 3
alembic upgrade head
```

### 2. Start the Application

```bash
# Start FastAPI server
uvicorn main:app --reload

# In another terminal, start the scheduler
python scheduler.py
```

### 3. Verify System Status

```bash
curl http://localhost:8000/health
# Response: {"status": "healthy"}
```

---

## Core Components & Examples

### A. Entity Canonicalization

**Problem:** "Brent Crude", "WTI Crude", "Crude Oil" treated as different entities

**Solution:** Resolve to canonical form

```python
from engines.entity_canonicalization import EntityCanonicalizationEngine
from core.database import SessionLocal

db = SessionLocal()
canonicalization = EntityCanonicalizationEngine(db)

# Resolve alias to canonical form
result = canonicalization.resolve_alias("Brent Crude")
# Output:
# {
#   "canonical_id": 42,
#   "canonical_name": "CRUDE_OIL",
#   "alias_type": "COMMON_NAME",
#   "confidence": 0.95,
#   "method": "exact_lookup"
# }

# Get canonical name directly
canonical = canonicalization.canonicalize_entity("WTI Crude")
# Output: "CRUDE_OIL"

# Create new alias mapping
canonicalization.create_alias(
    alias_name="Brent",
    canonical_entity_id=42,
    alias_type="ABBREVIATION",
    confidence=0.85
)
```

---

### B. Directional Impact Analysis

**Problem:** Know Crude Oil UP but not that it's POSITIVE for ONGC (producer) or NEGATIVE for IndiGo (airline)

**Solution:** Deterministic directional modeling

```python
from engines.directional_impact import DirectionalImpactEngine

db = SessionLocal()
directional = DirectionalImpactEngine(db)

# Determine direction
direction = directional.determine_direction(
    source_entity_name="Crude Oil",
    target_entity_name="ONGC",
    relationship_type="PRODUCER"
)
# Output:
# {
#   "entity": "ONGC",
#   "impact_direction": "DIRECT",
#   "reason": "Oil producer benefits when crude prices rise",
#   "confidence": 0.92,
#   "impact_strength": 0.90,
#   "source": "database"
# }

# Calculate actual effect
event_direction = "UP"  # Crude oil up
effect = directional.calculate_directional_effect(event_direction, direction)
# Output:
# {
#   "target_direction": "UP",
#   "confidence": 0.828,
#   "reason": "Oil producer benefits when crude prices rise"
# }

# Find all beneficiaries of an event
beneficiaries = directional.calculate_positive_exposure(
    "Crude oil prices surge to 5-year high",
    ["ONGC", "Reliance", "IndiGo", "HDFC", "TCS"]
)
# Output: [ONGC, Reliance identified as POSITIVE]

# Find all casualties
casualties = directional.calculate_negative_exposure(
    "Crude oil prices surge to 5-year high",
    ["ONGC", "Reliance", "IndiGo", "HDFC", "TCS"]
)
# Output: [IndiGo identified as NEGATIVE due to aviation fuel costs]
```

---

### C. Historical Learning & Pattern Matching

**Problem:** Similarity scoring is placeholder logic; system doesn't learn from history

**Solution:** Weighted pattern matching and outcome prediction

```python
from engines.historical_learning import HistoricalLearningEngine

db = SessionLocal()
historical = HistoricalLearningEngine(db)

# Find similar past events
event = {
    "event_type": "COMMODITY_SHOCK",
    "theme": "Oil Supply Disruption",
    "entities": ["Crude Oil", "ONGC", "IndiGo"],
    "sectors": ["Energy", "Aviation"],
    "commodities": ["Crude Oil"],
    "capital_flows": [],
    "market_regime": "BULL"
}

similar = historical.find_similar_events(event, limit=50)
# Output:
# [
#   {
#     "pattern_id": 15,
#     "event_type": "COMMODITY_SHOCK",
#     "similarity_score": 0.87,
#     "occurrence_count": 23,
#     "success_rate": 0.74,
#     "average_return": 0.032,
#     "confidence_score": 0.79,
#     "occurrences": [...]
#   },
#   ...
# ]

# Predict outcomes
predictions = historical.predict_expected_outcomes(similar, event["entities"])
# Output:
# {
#   "expected_winners": [
#     {
#       "entity": "ONGC",
#       "confidence": 0.68,
#       "reason": "Similar event on 2022-03-14"
#     },
#     {
#       "entity": "Reliance",
#       "confidence": 0.62,
#       "reason": "Similar event on 2021-09-22"
#     }
#   ],
#   "expected_losers": [
#     {
#       "entity": "IndiGo",
#       "confidence": 0.71,
#       "reason": "Similar event on 2022-06-09"
#     }
#   ],
#   "confidence": 0.68,
#   "historical_reliability": 0.74,
#   "similar_events_count": 47
# }

# Record outcome for learning
historical.record_historical_outcome(
    event_type="COMMODITY_SHOCK",
    entity_id=1,  # ONGC
    impact_direction="POSITIVE",
    impact_score=0.78,
    outcome_strength="STRONG",
    theme_name="Oil Supply Disruption",
    market_regime="BULL"
)
```

---

### D. Portfolio Intelligence

**Problem:** Portfolio analysis uses only direct impacts; doesn't leverage directional intelligence

**Solution:** Comprehensive multi-layer holding analysis

```python
from engines.portfolio_intelligence_engine import PortfolioIntelligenceEngine

db = SessionLocal()
portfolio_engine = PortfolioIntelligenceEngine(db)

# Evaluate single holding with full intelligence
holding_analysis = portfolio_engine.evaluate_holding_with_intelligence(holding_id=5)
# Output:
# {
#   "ticker": "INDIGO",
#   "entity": "IndiGo",
#   "portfolio_weight": 3.5,
#   "direct_exposure": {
#     "beneficiary_of": [],
#     "casualty_of": [
#       {
#         "source": "Crude Oil",
#         "impact_direction": "INVERSE",
#         "reason": "Fuel costs decline when crude falls"
#       }
#     ]
#   },
#   "indirect_exposure": {
#     "via_suppliers": [...],
#     "via_customers": [...],
#     "via_competitors": [...]
#   },
#   "historical_analysis": {
#     "expected_winners": [],
#     "expected_losers": [...],
#     "historical_reliability": 0.72,
#     "confidence": 0.65
#   }
# }

# Get daily portfolio summary
daily_summary = portfolio_engine.get_daily_summary(db, portfolio_id=1)
# Output includes enhanced holding analysis with directional intelligence
```

---

### E. Hermes Daily Briefing

**Problem:** Briefings lack institutional-grade analysis with evidence chains

**Solution:** 6-section briefing with auditable conclusions

```python
from services.report_generator import ReportGenerator
from core.database import SessionLocal

db = SessionLocal()
report_gen = ReportGenerator(db)

# Generate comprehensive Hermes briefing
event_data = {
    "title": "Crude Oil Surge to 5-Year High Amid OPEC+ Production Cuts",
    "event_type": "COMMODITY_SHOCK",
    "description": "OPEC+ announced unexpected production cuts, driving crude oil prices 12% higher...",
    "theme": "Oil Supply Tightening",
    "entities": ["Crude Oil", "ONGC", "Reliance", "IndiGo", "SpiceJet", "IGL"],
    "sectors": ["Energy", "Aviation", "Gas Distribution"],
    "commodities": ["Crude Oil", "Natural Gas"],
    "capital_flows": ["FII Outflows from Cyclicals"],
    "market_regime": "BULL"
}

briefing = report_gen.generate_hermes_daily_briefing(event_data, db)
print(briefing)

# Output: 80+ line institutional report with all 6 sections:
# ================================================================================
# HERMES DAILY BRIEFING — MARKET INTELLIGENCE ANALYST REPORT
# Report Date: 2024-06-19
# ================================================================================
#
# EVENT: Crude Oil Surge to 5-Year High Amid OPEC+ Production Cuts
# Type: COMMODITY_SHOCK
# Theme: Oil Supply Tightening
#
# Description:
# OPEC+ announced unexpected production cuts, driving crude oil prices 12% higher...
#
# ================================================================================
# 1. DIRECT BENEFICIARIES
# ================================================================================
#
#   ✅ ONGC
#      Confidence: 92.0%
#      Impact Strength: 90.0%
#      Reason: Oil producer benefits when crude prices rise
#
#   ✅ Reliance
#      Confidence: 88.0%
#      Impact Strength: 85.0%
#      Reason: Integrated energy company with upstream exposure
#
# ================================================================================
# 2. DIRECT CASUALTIES
# ================================================================================
#
#   ⚠️  IndiGo
#      Confidence: 85.0%
#      Impact Strength: 75.0%
#      Reason: Aviation fuel costs rise with crude oil prices
#
#   ⚠️  SpiceJet
#      Confidence: 84.0%
#      Impact Strength: 80.0%
#      Reason: High fuel cost exposure from rapid oil price increases
#
# ================================================================================
# 3. HISTORICAL ANALOGS
# ================================================================================
#
#   Found 47 similar historical events:
#
#   [1] Event Type: COMMODITY_SHOCK
#       Theme: Oil Supply Disruption
#       Similarity Score: 87.0%
#       Occurrence Count: 23
#       Historical Success Rate: 74.0%
#       Average Return: 3.20%
#       Confidence: 79.0%
#
#   [2] Event Type: COMMODITY_SHOCK
#       Theme: OPEC Production Cut
#       Similarity Score: 81.0%
#       ...
#
# ================================================================================
# 4. EXPECTED OUTCOMES
# ================================================================================
#
#   EXPECTED WINNERS:
#
#     ✅ ONGC
#        Confidence: 68.0%
#        Reason: Similar event on 2022-03-14
#
#     ✅ Reliance
#        Confidence: 62.0%
#        Reason: Similar event on 2021-09-22
#
#   EXPECTED LOSERS:
#
#     ⚠️  IndiGo
#        Confidence: 71.0%
#        Reason: Similar event on 2022-06-09
#
# ================================================================================
# 5. PORTFOLIO IMPACT
# ================================================================================
#
#   Net Portfolio Bias: PENDING (calculated against portfolio holdings)
#   Beneficiary Analysis: See section 1
#   Risk Analysis: See section 2
#
# ================================================================================
# 6. CONFIDENCE ASSESSMENT
# ================================================================================
#
#   Beneficiary Analysis Confidence: 86.0%
#   Casualty Analysis Confidence: 84.0%
#   Historical Reliability: 74.0%
#
#   OVERALL CONFIDENCE: 81.0%
#   Confidence Rating: HIGH
#
# ================================================================================
# EVIDENCE CHAIN & REASONING
# ================================================================================
#
#   Event Classification: COMMODITY_SHOCK
#   Affected Entities: Crude Oil, ONGC, Reliance, IndiGo, SpiceJet, IGL
#   Related Sectors: Energy, Aviation, Gas Distribution
#   Commodity Exposure: Crude Oil, Natural Gas
#   Capital Flow Impact: FII Outflows from Cyclicals
#   Market Regime: BULL
#
# ================================================================================
# END OF BRIEFING
# ================================================================================
```

---

## Data Flow Examples

### Real-Time Document Collection

```python
from collectors.reuters_collector import ReutersCollector
from collectors.nse_collector import NSECollector
from collectors.bse_collector import BSECollector
from collectors.sebi_collector import SEBICollector
from collectors.rbi_collector import RBICollector
from collectors.fii_dii_collector import FIIDIICollector, CommodityCollector, EarningsCollector

# These run automatically every 15 minutes via scheduler
# Or trigger manually:

collectors = [
    ReutersCollector(),
    NSECollector(),
    BSECollector(),
    SEBICollector(),
    RBICollector(),
    FIIDIICollector(),
    CommodityCollector(),
    EarningsCollector()
]

for collector in collectors:
    collector.process()
    # Raw documents stored with content_hash, source_credibility, published_at, ingested_at
```

### Document Deduplication

```python
from services.deduplication_service import DocumentDeduplicationService

# Check if document already exists
content = "ONGC releases Q1 earnings..."
content_hash = DocumentDeduplicationService.generate_content_hash(content)

is_dup = DocumentDeduplicationService.is_duplicate(db, content_hash)
# False if new, True if duplicate

# Mark document as processed
DocumentDeduplicationService.mark_processed(db, document_id=123)

# Get unprocessed documents
unprocessed = DocumentDeduplicationService.get_unprocessed_documents(db, limit=100)
```

---

## Configuration & Tuning

### Entity Canonicalization Confidence Threshold

```python
# In EntityCanonicalizationEngine.__init__:
self.fuzzy_threshold = 85  # Require 85% match for fuzzy matching
```

### Directional Impact Cache

```python
# Cache stores impact determinations to avoid redundant LLM calls
# Cache key: "source_target_relationship"
# Cleared on engine restart
```

### Historical Pattern Similarity Weights

Edit in `HistoricalLearningEngine.SIMILARITY_WEIGHTS`:

```python
SIMILARITY_WEIGHTS = {
    "event_type": 0.25,
    "sector_overlap": 0.20,
    "commodity_overlap": 0.20,
    "theme_overlap": 0.15,
    "capital_flow_overlap": 0.10,
    "market_regime": 0.10
}
```

---

## Monitoring & Logging

All major operations log to structlog with context:

```
2024-06-19 14:23:15.234 | INFO | ReutersCollector | Fetching Reuters markets feed
2024-06-19 14:23:18.891 | INFO | ReutersCollector | Added 5 new documents
2024-06-19 14:23:45.012 | INFO | EntityCanonicalizationEngine | Resolved alias: Brent Crude → CRUDE_OIL (confidence: 0.95)
2024-06-19 14:24:02.456 | INFO | DirectionalImpactEngine | Determined direction: Crude Oil → ONGC = DIRECT (confidence: 0.92)
2024-06-19 14:24:33.789 | INFO | HistoricalLearningEngine | Found 47 similar events for COMMODITY_SHOCK
2024-06-19 14:25:10.345 | INFO | PortfolioIntelligenceEngine | Generated daily summary for portfolio 1
2024-06-19 14:25:45.678 | INFO | ReportGenerator | Generated Hermes daily briefing
```

---

## Performance Notes

- **Entity Canonicalization:** Index on alias_name and canonical_entity_id for O(1) exact lookups
- **Directional Impact:** LLM caching prevents redundant API calls
- **Historical Learning:** Indexes on event_date and entity_id for fast similarity searches
- **Database:** Recommend connection pooling with pool_size=20 for concurrent requests

---

## Error Handling

All engines gracefully handle errors:

- Missing entities: Created automatically
- LLM timeouts: Use fuzzy matching fallback
- Database errors: Logged and rolled back
- Collector failures: Logged but don't block other collectors

---

## Future Enhancements

1. Real-time streaming collectors (WebSocket)
2. Sentiment analysis for news
3. Advanced ML models for impact prediction
4. Custom user-defined relationships
5. Backtesting framework
6. Multi-asset class support (crypto, forex)

---

**Documentation Version:** 1.0
**Last Updated:** 2024-06-19
