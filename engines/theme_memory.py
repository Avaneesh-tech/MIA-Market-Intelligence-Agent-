from sqlalchemy.orm import Session
from models.event import MarketEvent
from models.theme import Theme
from core.database import SessionLocal
from core.logger import logger
from engines.base import OpenRouterClient
from datetime import datetime, timezone

class ThemeMemoryEngine:
    def __init__(self):
        self.llm_client = OpenRouterClient()

    def get_or_create_theme(self, db: Session, name: str) -> Theme:
        theme = db.query(Theme).filter(Theme.theme_name == name).first()
        if not theme:
            theme = Theme(
                theme_id=name.lower().replace(" ", "_"),
                theme_name=name,
                status="EMERGING",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                days_active=1,
                strength_score=50.0
            )
            db.add(theme)
            db.flush()
        return theme

    def process_events(self):
        logger.info("Starting Theme Memory Engine")
        db: Session = SessionLocal()
        try:
            # Look at recent events
            recent_events = db.query(MarketEvent).order_by(MarketEvent.created_at.desc()).limit(10).all()
            
            for event in recent_events:
                self.extract_themes(db, event)
                
            db.commit()
            logger.info("Theme Memory Engine completed")
        except Exception as e:
            db.rollback()
            logger.error("Error in Theme Memory Engine", error=str(e))
        finally:
            db.close()

    def extract_themes(self, db: Session, event: MarketEvent):
        prompt = f"""
        Extract market themes associated with the following event.
        Return a JSON object with a list 'themes', each containing 'theme_name' and 'impact' (POSITIVE, NEGATIVE, MIXED).
        Examples of themes: Defense Spending Growth, AI Infrastructure Buildout, RBI Easing Cycle.

        Event Title: {event.title}
        Event Description: {event.description}
        """
        result = self.llm_client.extract_json(prompt)
        themes = result.get("themes", [])
        
        for t in themes:
            if "theme_name" in t:
                theme = self.get_or_create_theme(db, t["theme_name"])
                theme.last_seen = datetime.now(timezone.utc)
                theme.days_active = (theme.last_seen - theme.first_seen).days + 1
                theme.strength_score = min(100.0, theme.strength_score + 5.0)
                
                # Simple status transition based on score
                if theme.strength_score > 80:
                    theme.status = "ACCELERATING"
                elif theme.strength_score > 60:
                    theme.status = "ACTIVE"
                
                db.add(theme)
                logger.info(f"Updated theme: {theme.theme_name} to status {theme.status}")
