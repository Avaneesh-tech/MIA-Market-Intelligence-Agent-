import requests
from datetime import datetime
from typing import List
from collectors.base import BaseCollector
from core.logger import logger
from bs4 import BeautifulSoup

class BSECollector(BaseCollector):
    """
    Collects BSE (Bombay Stock Exchange) announcements, corporate actions,
    and market data from official BSE sources.
    """
    
    def __init__(self):
        super().__init__("BSE", source_credibility=0.98)
        self.base_url = "https://www.bseindia.com"
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch BSE announcements and corporate actions"""
        articles = []
        
        try:
            # Fetch from BSE announcements
            announcements_url = f"{self.base_url}/Default.aspx"
            logger.info("Fetching BSE announcements")
            
            response = requests.get(announcements_url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Parse announcements
            for item in soup.find_all(['a', 'tr'], limit=50):
                link = item.find('a') if item.name == 'tr' else item
                if link:
                    try:
                        article = {
                            "title": link.get_text(strip=True),
                            "url": self._build_absolute_url(link.get('href', '')),
                            "published_at": datetime.utcnow(),
                            "content": link.get_text(strip=True)
                        }
                        if article["url"] and article["title"]:
                            articles.append(article)
                    except Exception as e:
                        logger.debug(f"Error parsing BSE item: {str(e)}")
                        continue
        
        except Exception as e:
            logger.error(f"Error fetching BSE data: {str(e)}")
        
        return articles
    
    def _build_absolute_url(self, relative_url: str) -> str:
        """Build absolute URL from relative path"""
        if not relative_url:
            return ""
        if relative_url.startswith('http'):
            return relative_url
        if relative_url.startswith('/'):
            return f"{self.base_url}{relative_url}"
        return f"{self.base_url}/{relative_url}"
