from hashlib import sha256
from datetime import datetime
from sqlalchemy.orm import Session
from models.document import RawDocument
from core.logger import logger
from typing import Optional

class DocumentDeduplicationService:
    """Service for managing document deduplication based on content hash"""
    
    @staticmethod
    def generate_content_hash(content: str) -> str:
        """Generate SHA256 hash of content for deduplication"""
        return sha256(content.encode('utf-8')).hexdigest()
    
    @staticmethod
    def is_duplicate(db: Session, content_hash: str) -> bool:
        """Check if document with same content hash already exists"""
        existing = db.query(RawDocument).filter(
            RawDocument.content_hash == content_hash
        ).first()
        return existing is not None
    
    @staticmethod
    def mark_processed(db: Session, document_id: int) -> bool:
        """Mark document as processed"""
        try:
            doc = db.query(RawDocument).filter(RawDocument.id == document_id).first()
            if doc:
                doc.processed_flag = True
                db.commit()
                logger.info(f"Marked document {document_id} as processed")
                return True
            return False
        except Exception as e:
            logger.error(f"Error marking document as processed: {str(e)}")
            db.rollback()
            return False
    
    @staticmethod
    def get_unprocessed_documents(db: Session, limit: int = 100) -> list:
        """Retrieve unprocessed documents for further processing"""
        try:
            docs = db.query(RawDocument).filter(
                RawDocument.processed_flag == False
            ).order_by(RawDocument.ingested_at.desc()).limit(limit).all()
            return docs
        except Exception as e:
            logger.error(f"Error retrieving unprocessed documents: {str(e)}")
            return []
    
    @staticmethod
    def get_document_by_hash(db: Session, content_hash: str) -> Optional[RawDocument]:
        """Retrieve document by its content hash"""
        return db.query(RawDocument).filter(
            RawDocument.content_hash == content_hash
        ).first()
    
    @staticmethod
    def clean_old_duplicates(db: Session, days_retention: int = 30) -> int:
        """Remove duplicate documents older than retention period, keeping latest"""
        # This is a utility for database maintenance
        # For each content_hash, keep only the most recent document
        # Delete older duplicates
        pass
