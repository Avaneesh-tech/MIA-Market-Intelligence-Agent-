from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.config import settings
from core.logger import logger

try:
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error("Failed to connect to database", error=str(e))
    raise e

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
