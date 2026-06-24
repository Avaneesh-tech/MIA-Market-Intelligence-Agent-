#!/usr/bin/env python
"""Quick startup verification script"""

print("Verifying imports...")
try:
    print("[*] Importing FastAPI...")
    from fastapi import FastAPI
    
    print("[*] Importing SQLAlchemy...")
    from sqlalchemy.orm import Session
    
    print("[*] Importing core modules...")
    from core.logger import logger, setup_logging
    from core.database import SessionLocal, get_db
    from core.config import settings
    
    print("[*] Importing models...")
    from models import Base
    from models.document import RawDocument
    from models.entity import Entity, EntityRelationship, EventImpact
    from models.entity_alias import EntityAlias
    from models.impact_direction import ImpactRelationship
    from models.historical_outcome import HistoricalOutcome
    from models.event import MarketEvent
    
    print("[*] Importing engines...")
    from engines.entity_canonicalization import EntityCanonicalizationEngine
    from engines.directional_impact import DirectionalImpactEngine
    from engines.historical_learning import HistoricalLearningEngine
    
    print("[*] Importing services...")
    from services.deduplication_service import DocumentDeduplicationService
    from services.report_generator import ReportGenerator
    
    print("[*] Importing collectors...")
    from collectors.reuters_collector import ReutersCollector
    from collectors.nse_collector import NSECollector
    from collectors.bse_collector import BSECollector
    
    print("\n[SUCCESS] ALL IMPORTS SUCCESSFUL!")
    print("\nDatabase URL:", settings.DATABASE_URL)
    print("Redis URL:", settings.REDIS_URL)
    print("OpenRouter API Key:", "SET" if settings.OPENROUTER_API_KEY else "NOT SET")
    
except Exception as e:
    print(f"\n[ERROR] IMPORT ERROR: {str(e)}")
    import traceback
    traceback.print_exc()
    exit(1)
