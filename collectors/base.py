from abc import ABC, abstractmethod
from typing import List
from datetime import datetime
from sqlalchemy.orm import Session
from models.document import RawDocument
from core.database import SessionLocal
from core.logger import logger
import hashlib

class BaseCollector(ABC):
    def __init__(self, name: str, source_credibility: float = 0.7):
        self.name = name
        self.source_credibility = source_credibility

    @abstractmethod
    def fetch_data(self) -> List[dict]:
        """
        Fetch data from the source.
        Returns a list of dicts with keys: 
        - title (str)
        - url (str)
        - published_at (datetime)
        - content (str)
        """
        pass

    @staticmethod
    def _generate_content_hash(content: str) -> str:
        """Generate SHA256 hash of content for deduplication"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def process(self):
        logger.info(f"Starting collector: {self.name}")
        db: Session = SessionLocal()
        try:
            raw_data = self.fetch_data()
            new_docs_count = 0
            
            for item in raw_data:
                content_hash = self._generate_content_hash(item["content"])
                
                # Deduplication by content hash
                existing_doc = db.query(RawDocument).filter(
                    RawDocument.content_hash == content_hash
                ).first()
                
                if not existing_doc:
                    doc = RawDocument(
                        source=self.name,
                        title=item["title"],
                        url=item["url"],
                        published_at=item["published_at"],
                        content=item["content"],
                        content_hash=content_hash,
                        source_credibility=self.source_credibility,
                        ingested_at=datetime.utcnow(),
                        processed_flag=False
                    )
                    db.add(doc)
                    new_docs_count += 1
            
            db.commit()
            logger.info(f"Collector {self.name} finished. Added {new_docs_count} new documents.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error in collector {self.name}", error=str(e))
        finally:
            db.close()
