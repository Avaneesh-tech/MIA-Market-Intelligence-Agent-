from fastapi import FastAPI
from api.routes import router
from core.logger import setup_logging, logger
from core.database import SessionLocal
from services import seed_all_mappings
from engines.entity_canonicalization import EntityCanonicalizationEngine

setup_logging()

app = FastAPI(
    title="Market Intelligence Engine",
    description="Backend API for Market Event Detection and Intelligence",
    version="1.0.0"
)

app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up Market Intelligence API")
    db = SessionLocal()
    try:
        seed_all_mappings(db)
        logger.info("Seeded initial relationship mappings")
        
        # Initialize entity canonicalization aliases
        canonicalization_engine = EntityCanonicalizationEngine(db)
        aliases_created = canonicalization_engine.initialize_common_aliases()
        logger.info(f"Initialized {aliases_created} entity aliases")
        
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
    finally:
        db.close()

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

