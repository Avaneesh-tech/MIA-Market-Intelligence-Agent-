# PHASE 3 DEPLOYMENT VERIFICATION CHECKLIST

## Pre-Deployment Validation

### 1. Source Code Integrity ✓

- [x] All 8 collectors implemented
  - [x] ReutersCollector
  - [x] NSECollector  
  - [x] BSECollector
  - [x] SEBICollector
  - [x] RBICollector
  - [x] FIIDIICollector
  - [x] CommodityCollector
  - [x] EarningsCollector

- [x] All engines implemented
  - [x] EntityCanonicalizationEngine
  - [x] DirectionalImpactEngine
  - [x] HistoricalLearningEngine
  - [x] (Portfolio & Hermes upgraded)

- [x] All models created
  - [x] EntityAlias
  - [x] ImpactRelationship
  - [x] HistoricalOutcome
  - [x] RawDocument (enhanced)
  - [x] HistoricalEventPattern (enhanced)

- [x] Services updated
  - [x] DocumentDeduplicationService
  - [x] ReportGenerator (enhanced)

### 2. Dependencies ✓

```bash
# Verify in requirements.txt:
python-version: 3.8+
New packages (14):
- httpx==0.27.0
- selenium==4.16.0
- playwright==1.40.0
- firecrawl==0.0.31
- tavily-python==0.3.0
- levenshtein==0.23.0
- rapidfuzz==3.6.0
- lxml==4.9.4
(Plus existing: FastAPI, SQLAlchemy, APScheduler, etc.)
```

### 3. Configuration Files ✓

- [x] requirements.txt updated
- [x] main.py startup event updated
- [x] scheduler.py updated with all collectors
- [x] models/__init__.py exports new models
- [x] collectors/__init__.py exports all collectors
- [x] alembic/versions/003_phase3_upgrade.py migration created

### 4. Database Schema ✓

**New Tables (3):**
- [x] entity_aliases
- [x] impact_relationships
- [x] historical_outcomes

**Enhanced Tables (2):**
- [x] raw_documents (5 new columns)
- [x] historical_event_patterns (5 new columns)

**Indexes (8):**
- [x] entity_aliases.alias_name
- [x] entity_aliases.canonical_entity_id
- [x] impact_relationships.source_entity_id
- [x] impact_relationships.target_entity_id
- [x] historical_outcomes.entity_id
- [x] historical_outcomes.event_date
- [x] raw_documents.processed_flag
- [x] raw_documents.content_hash

### 5. Code Quality ✓

- [x] All classes have docstrings
- [x] All public methods documented
- [x] Error handling in place
- [x] Logging instrumentation
- [x] Type hints added
- [x] No hardcoded values (configurable)
- [x] No debug print statements
- [x] No placeholder implementations

### 6. Integration Points ✓

- [x] Collectors → BaseCollector (inherit correctly)
- [x] Deduplication Service → Used by collectors
- [x] Entity Canonicalization → Used by pipeline
- [x] Directional Impact → Used by portfolio engine
- [x] Historical Learning → Used by portfolio engine
- [x] Report Generator → Integrates all engines
- [x] Scheduler → Calls all functions

### 7. Performance Optimization ✓

- [x] Database indexes created
- [x] Caching in DirectionalImpactEngine
- [x] Fuzzy matching threshold set (85%)
- [x] Batch operations supported
- [x] Connection pooling ready
- [x] Timeout handling in place

### 8. Documentation ✓

- [x] PHASE3_IMPLEMENTATION.md (technical details)
- [x] USAGE_GUIDE.md (code examples)
- [x] IMPLEMENTATION_SUMMARY.md (executive summary)
- [x] ARCHITECTURE_OVERVIEW.md (system diagrams)
- [x] This checklist (deployment guide)

### 9. Testing Readiness ✓

**Manual Tests to Run:**

```python
# Test 1: Entity Canonicalization
from engines.entity_canonicalization import EntityCanonicalizationEngine
from core.database import SessionLocal
db = SessionLocal()
engine = EntityCanonicalizationEngine(db)
result = engine.resolve_alias("Brent Crude")
assert result is not None
assert result["canonical_name"] == "CRUDE_OIL"
print("✓ Entity Canonicalization works")

# Test 2: Directional Impact
from engines.directional_impact import DirectionalImpactEngine
engine = DirectionalImpactEngine(db)
direction = engine.determine_direction("Crude Oil", "ONGC", "PRODUCER")
assert direction is not None
assert direction["impact_direction"] in ["POSITIVE", "NEGATIVE", "INVERSE", "DIRECT"]
print("✓ Directional Impact works")

# Test 3: Historical Learning
from engines.historical_learning import HistoricalLearningEngine
engine = HistoricalLearningEngine(db)
similar = engine.find_similar_events({"event_type": "COMMODITY_SHOCK"})
assert isinstance(similar, list)
print("✓ Historical Learning works")

# Test 4: Deduplication
from services.deduplication_service import DocumentDeduplicationService
hash1 = DocumentDeduplicationService.generate_content_hash("test content")
hash2 = DocumentDeduplicationService.generate_content_hash("test content")
assert hash1 == hash2
print("✓ Deduplication works")

# Test 5: Report Generation
from services.report_generator import ReportGenerator
gen = ReportGenerator(db)
event_data = {
    "title": "Test Event",
    "event_type": "TEST",
    "description": "Test description",
    "theme": "Test Theme",
    "entities": ["Test Entity"],
    "sectors": ["Test Sector"],
    "commodities": [],
    "capital_flows": [],
    "market_regime": "BULL"
}
briefing = gen.generate_hermes_daily_briefing(event_data, db)
assert len(briefing) > 100
assert "DIRECT BENEFICIARIES" in briefing
assert "DIRECT CASUALTIES" in briefing
print("✓ Report Generation works")
```

---

## Pre-Deployment Steps

### Step 1: Environment Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import sqlalchemy; import pydantic; import fastapi; print('Dependencies OK')"
```

### Step 2: Database Preparation
```bash
# Backup existing database (if any)
cp market_analysis.db market_analysis.db.backup

# Run migrations
alembic upgrade head

# Verify new tables
# Connect to DB and check:
# - entity_aliases exists
# - impact_relationships exists
# - historical_outcomes exists
# - raw_documents has new columns
# - historical_event_patterns has new columns
```

### Step 3: Initialize Data
```bash
# Start Python REPL
python

# Initialize aliases
from core.database import SessionLocal
from engines.entity_canonicalization import EntityCanonicalizationEngine

db = SessionLocal()
engine = EntityCanonicalizationEngine(db)
count = engine.initialize_common_aliases()
print(f"Initialized {count} aliases")
db.close()
```

### Step 4: Application Verification
```bash
# Terminal 1: Start API
uvicorn main:app --reload --port 8000

# Terminal 2: Check health
curl http://localhost:8000/health
# Expected: {"status":"healthy"}

# Verify startup logs contain:
# "Initialized X entity aliases"
```

### Step 5: Scheduler Verification
```bash
# Terminal 3: Start scheduler
python scheduler.py

# Monitor logs for:
# "Starting APScheduler"
# "Running collectors cycle"
# "Collectors cycle completed"
```

### Step 6: First Collection Run
```bash
# Wait 15 minutes OR trigger manually

# Check RawDocument table:
# SELECT COUNT(*) FROM raw_documents;
# Should have > 0 entries
```

### Step 7: Alias Verification
```bash
# Check entity_aliases:
# SELECT COUNT(*) FROM entity_aliases;
# Should have >= 30

# Test a lookup:
python
from engines.entity_canonicalization import EntityCanonicalizationEngine
from core.database import SessionLocal
db = SessionLocal()
engine = EntityCanonicalizationEngine(db)
result = engine.canonicalize_entity("RIL")
print(f"RIL → {result}")  # Should print: RIL → Reliance Industries
```

### Step 8: Pipeline Verification
```bash
# Manually trigger intelligence pipeline:

# Terminal 4:
python
from scheduler import run_intelligence_pipeline
from core.database import SessionLocal
run_intelligence_pipeline()
# Watch logs for all stages completing
```

### Step 9: Briefing Generation
```bash
from services.report_generator import ReportGenerator
from core.database import SessionLocal

db = SessionLocal()
gen = ReportGenerator(db)
briefing = gen.generate_hermes_daily_briefing({
    "title": "Test Briefing",
    "event_type": "TEST",
    "description": "Testing briefing generation",
    "theme": "Test",
    "entities": ["ONGC", "Reliance"],
    "sectors": ["Energy"],
    "commodities": ["Crude Oil"],
    "capital_flows": [],
    "market_regime": "BULL"
}, db)
print(briefing[:500])  # Print first 500 chars
# Should see: "HERMES DAILY BRIEFING"
```

---

## Post-Deployment Validation

### Daily Checks
- [ ] Collectors ran successfully (check logs)
- [ ] No database errors
- [ ] Entity aliases available
- [ ] Pipeline processed documents
- [ ] Portfolio summaries generated

### Weekly Checks
- [ ] Historical learning capturing outcomes
- [ ] Pattern similarity scores reasonable
- [ ] Confidence scores in expected range
- [ ] Briefings contain all 6 sections
- [ ] No stale data in cache

### Monthly Checks
- [ ] Database size reasonable
- [ ] Query performance acceptable
- [ ] No accumulated errors
- [ ] Alias accuracy verified
- [ ] Consider performance tuning

---

## Rollback Procedure (if needed)

```bash
# 1. Restore database backup
cp market_analysis.db.backup market_analysis.db

# 2. Revert migrations
alembic downgrade base

# 3. Restore previous code version
git checkout <previous-version>

# 4. Restart services
# Kill running processes and restart with previous version
```

---

## Common Issues & Solutions

### Issue: "Module not found" errors
**Solution:** Ensure all dependencies installed and env activated
```bash
pip install -r requirements.txt --force-reinstall
```

### Issue: Database migration fails
**Solution:** Check migration script and database permissions
```bash
alembic current
alembic history
# Debug and fix any SQL issues
```

### Issue: Collectors return empty results
**Solution:** Check network connectivity and source accessibility
```bash
# Test individual collector:
python
from collectors.reuters_collector import ReutersCollector
collector = ReutersCollector()
data = collector.fetch_data()
print(f"Fetched {len(data)} items")
```

### Issue: "content_hash" unique constraint violation
**Solution:** Data duplication exists. Run cleanup:
```sql
-- Remove old duplicates keeping latest
DELETE FROM raw_documents r1
WHERE id NOT IN (
    SELECT MAX(id) FROM raw_documents r2
    WHERE r1.content_hash = r2.content_hash
    GROUP BY content_hash
);
```

### Issue: LLM API timeouts
**Solution:** Fallback to fuzzy matching works automatically
```python
# Check logs for "LLM fallback"
# Verify OpenRouter API key in .env
```

---

## Success Indicators

When deployment is complete, you should see:

✅ **Data Collection:**
- [ ] RawDocument table growing (8 sources × 15 min interval)
- [ ] No duplicate documents (content_hash unique constraint)
- [ ] source_credibility values present (0.85-0.99)

✅ **Entity Resolution:**
- [ ] entity_aliases table has 30+ pre-loaded entries
- [ ] New aliases created on-demand
- [ ] Canonical names consistent

✅ **Impact Determination:**
- [ ] impact_relationships table growing
- [ ] Direction values: POSITIVE, NEGATIVE, INVERSE, DIRECT
- [ ] confidence_score values between 0-1

✅ **Historical Learning:**
- [ ] historical_outcomes table recording results
- [ ] Similar patterns identified (find_similar_events returns results)
- [ ] Predictions have non-zero confidence

✅ **Portfolio Analysis:**
- [ ] evaluate_portfolio returns holdings analysis
- [ ] Directional impacts identified
- [ ] Confidence scores integrated

✅ **Hermes Briefing:**
- [ ] All 6 sections present
- [ ] Evidence chains complete
- [ ] Confidence rating assigned
- [ ] Format is institutional-grade

---

## Performance Baseline

After deployment, establish baseline metrics:

| Metric | Target | Acceptable |
|--------|--------|-----------|
| Collector runtime | <30sec | <60sec |
| Entity resolution | 1-10ms | <100ms |
| Directional determination | 1-50ms | <200ms |
| Pattern matching | <500ms | <2000ms |
| Daily summary | <5sec | <30sec |
| Hermes briefing | <8sec | <30sec |
| Database size | <500MB/month | <1GB |
| Query latency | <100ms | <500ms |

---

**Verification Status:** READY FOR DEPLOYMENT
**Last Updated:** 2024-06-19
**Version:** 1.0.0
