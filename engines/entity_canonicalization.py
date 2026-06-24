from sqlalchemy.orm import Session
from rapidfuzz import fuzz
from typing import Optional, List, Dict, Tuple
from models.entity import Entity
from models.entity_alias import EntityAlias
from engines.base import OpenRouterClient
from core.logger import logger
import json

class EntityCanonicalizationEngine:
    """
    Deterministic entity canonicalization layer.
    Resolves entity name variations to canonical form.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.llm_client = OpenRouterClient()
        self.fuzzy_threshold = 85  # 85% match threshold for fuzzy matching
    
    def resolve_alias(self, entity_name: str) -> Optional[Dict]:
        """
        Resolve an entity name to its canonical form.
        Returns: {canonical_id, canonical_name, alias_type, confidence}
        """
        logger.debug(f"Resolving alias: {entity_name}")
        
        # Step 1: Direct lookup in alias table
        exact_alias = self.db.query(EntityAlias).filter(
            EntityAlias.alias_name.ilike(entity_name.strip())
        ).first()
        
        if exact_alias:
            canonical = self.db.query(Entity).filter(
                Entity.id == exact_alias.canonical_entity_id
            ).first()
            return {
                "canonical_id": canonical.id,
                "canonical_name": canonical.name,
                "alias_type": exact_alias.alias_type,
                "confidence": exact_alias.confidence,
                "method": "exact_lookup"
            }
        
        # Step 2: Fuzzy matching against known aliases
        fuzzy_match = self._fuzzy_match_aliases(entity_name)
        if fuzzy_match:
            return fuzzy_match
        
        # Step 3: Fuzzy matching against entity names
        entity_match = self._fuzzy_match_entities(entity_name)
        if entity_match:
            return entity_match
        
        # Step 4: LLM-assisted fallback (only for low confidence cases)
        logger.warning(f"No direct match for entity: {entity_name}, attempting LLM resolution")
        llm_match = self._llm_resolve_entity(entity_name)
        if llm_match:
            return llm_match
        
        # Step 5: Return None if unable to resolve
        logger.warning(f"Could not resolve entity: {entity_name}")
        return None
    
    def canonicalize_entity(self, entity_name: str) -> Optional[str]:
        """
        Canonicalize an entity name to its standard form.
        Returns the canonical entity name or None if not found.
        """
        resolution = self.resolve_alias(entity_name)
        if resolution:
            return resolution["canonical_name"]
        return None
    
    def _fuzzy_match_aliases(self, entity_name: str) -> Optional[Dict]:
        """Fuzzy match against registered aliases"""
        aliases = self.db.query(EntityAlias).all()
        
        best_match = None
        best_score = 0
        
        for alias in aliases:
            score = fuzz.token_set_ratio(
                entity_name.lower(), 
                alias.alias_name.lower()
            )
            
            if score > self.fuzzy_threshold and score > best_score:
                best_score = score
                canonical = self.db.query(Entity).filter(
                    Entity.id == alias.canonical_entity_id
                ).first()
                best_match = {
                    "canonical_id": canonical.id,
                    "canonical_name": canonical.name,
                    "alias_type": alias.alias_type,
                    "confidence": (score / 100) * alias.confidence,
                    "method": "fuzzy_alias_match",
                    "score": score
                }
        
        return best_match
    
    def _fuzzy_match_entities(self, entity_name: str) -> Optional[Dict]:
        """Fuzzy match against entity names directly"""
        entities = self.db.query(Entity).all()
        
        best_match = None
        best_score = 0
        
        for entity in entities:
            score = fuzz.token_set_ratio(
                entity_name.lower(), 
                entity.name.lower()
            )
            
            if score > self.fuzzy_threshold and score > best_score:
                best_score = score
                best_match = {
                    "canonical_id": entity.id,
                    "canonical_name": entity.name,
                    "alias_type": "entity_match",
                    "confidence": score / 100,
                    "method": "fuzzy_entity_match",
                    "score": score
                }
        
        return best_match
    
    def _llm_resolve_entity(self, entity_name: str) -> Optional[Dict]:
        """LLM-assisted entity resolution as fallback"""
        prompt = f"""Given the entity name "{entity_name}", suggest the most likely canonical form 
        from these categories:
        - COMPANY: Indian companies or global companies with Indian operations
        - COMMODITY: Oil, gold, copper, agricultural products
        - INDEX: Stock indices like Nifty, Sensex, BSE, NSE
        - SECTOR: Banking, IT, Real Estate, Energy, etc.
        
        Respond with JSON:
        {{"canonical_name": "...", "entity_type": "...", "confidence": 0.0-1.0}}
        """
        
        try:
            result = self.llm_client.extract_json(prompt)
            if result and "canonical_name" in result:
                # Create or find entity
                entity = self.db.query(Entity).filter(
                    Entity.name == result["canonical_name"]
                ).first()
                
                if not entity:
                    entity = Entity(
                        name=result["canonical_name"],
                        entity_type=result.get("entity_type", "UNKNOWN")
                    )
                    self.db.add(entity)
                    self.db.commit()
                
                # Create alias mapping
                alias = EntityAlias(
                    alias_name=entity_name,
                    canonical_entity_id=entity.id,
                    alias_type="llm_resolved",
                    confidence=result.get("confidence", 0.6)
                )
                self.db.add(alias)
                self.db.commit()
                
                return {
                    "canonical_id": entity.id,
                    "canonical_name": entity.name,
                    "alias_type": "llm_resolved",
                    "confidence": result.get("confidence", 0.6),
                    "method": "llm_resolution"
                }
        except Exception as e:
            logger.error(f"LLM entity resolution failed: {str(e)}")
        
        return None
    
    def create_alias(self, alias_name: str, canonical_entity_id: int, 
                    alias_type: str, confidence: float = 0.8) -> bool:
        """Create a new alias mapping"""
        try:
            existing = self.db.query(EntityAlias).filter(
                EntityAlias.alias_name.ilike(alias_name.strip()),
                EntityAlias.canonical_entity_id == canonical_entity_id
            ).first()
            
            if existing:
                logger.warning(f"Alias {alias_name} already exists")
                return False
            
            alias = EntityAlias(
                alias_name=alias_name.strip(),
                canonical_entity_id=canonical_entity_id,
                alias_type=alias_type,
                confidence=confidence
            )
            self.db.add(alias)
            self.db.commit()
            logger.info(f"Created alias: {alias_name} -> {canonical_entity_id}")
            return True
        except Exception as e:
            logger.error(f"Error creating alias: {str(e)}")
            self.db.rollback()
            return False
    
    def bulk_create_aliases(self, aliases: List[Dict]) -> int:
        """
        Bulk create aliases.
        aliases: List of {alias_name, canonical_entity_id, alias_type, confidence}
        Returns count of created aliases
        """
        created_count = 0
        for alias_data in aliases:
            if self.create_alias(
                alias_data["alias_name"],
                alias_data["canonical_entity_id"],
                alias_data["alias_type"],
                alias_data.get("confidence", 0.8)
            ):
                created_count += 1
        return created_count
    
    def initialize_common_aliases(self) -> int:
        """Initialize database with common known aliases"""
        common_aliases = [
            # Oil companies
            ("Brent Crude", "CRUDE_OIL", "COMMODITY", "COMMON_NAME", 0.95),
            ("WTI Crude", "CRUDE_OIL", "COMMODITY", "COMMON_NAME", 0.95),
            ("Crude Oil", "CRUDE_OIL", "COMMODITY", "COMMON_NAME", 0.95),
            
            # Banks
            ("HDFCBANK", "HDFC Bank", "COMPANY", "ABBREVIATION", 0.95),
            ("HDFC BANK LTD", "HDFC Bank", "COMPANY", "ALTERNATIVE", 0.90),
            ("ICICIBANK", "ICICI Bank", "COMPANY", "ABBREVIATION", 0.95),
            
            # Energy
            ("RIL", "Reliance Industries", "COMPANY", "ABBREVIATION", 0.95),
            ("Reliance Inds", "Reliance Industries", "COMPANY", "ALTERNATIVE", 0.90),
            
            # Indices
            ("NIFTY50", "Nifty 50", "INDEX", "ABBREVIATION", 0.95),
            ("SENSEX", "BSE Sensex", "INDEX", "ABBREVIATION", 0.95),
        ]
        
        created_count = 0
        for alias_tuple in common_aliases:
            alias_name, canonical_name, entity_type, alias_type, confidence = alias_tuple
            
            # Ensure canonical entity exists
            canonical = self.db.query(Entity).filter(
                Entity.name == canonical_name
            ).first()
            
            if not canonical:
                canonical = Entity(name=canonical_name, entity_type=entity_type)
                self.db.add(canonical)
                self.db.commit()
            
            # Create alias
            if self.create_alias(alias_name, canonical.id, alias_type, confidence):
                created_count += 1
        
        return created_count
