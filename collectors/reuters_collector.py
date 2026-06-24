import requests
from datetime import datetime, timedelta
from typing import List
from collectors.base import BaseCollector
from core.logger import logger
from bs4 import BeautifulSoup
import feedparser

class ReutersCollector(BaseCollector):
    """
    Collects financial news and updates from Reuters feeds.
    Covers global markets, commodities, and economic updates.
    """
    
    def __init__(self):
        super().__init__("Reuters", source_credibility=0.95)
        self.base_url = "https://feeds.reuters.com"
        self.feeds = {
            "markets": f"{self.base_url}/finance/markets",
            "commodities": f"{self.base_url}/finance/commodities",
            "energy": f"{self.base_url}/finance/energy",
            "global": f"{self.base_url}/reuters.com/world"
        }
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch latest articles from Reuters feeds"""
        articles = []
        
        for feed_name, feed_url in self.feeds.items():
            try:
                logger.info(f"Fetching Reuters {feed_name} feed")
                response = requests.get(feed_url, timeout=self.timeout)
                response.raise_for_status()
                
                feed = feedparser.parse(response.content)
                
                for entry in feed.entries[:20]:  # Get latest 20 articles per feed
                    article = {
                        "title": entry.get("title", ""),
                        "url": entry.get("link", ""),
                        "published_at": self._parse_date(entry.get("published", "")),
                        "content": entry.get("summary", "")
                    }
                    
                    if article["url"] and article["title"]:
                        articles.append(article)
                
            except Exception as e:
                logger.error(f"Error fetching Reuters {feed_name}: {str(e)}")
                continue
        
        return articles
    
    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """Parse various date formats from Reuters"""
        try:
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            try:
                # Try parsing common formats
                return datetime.strptime(date_str[:19], "%Y-%m-%dT%H:%M:%S")
            except:
                return datetime.utcnow()


class NSECollector(BaseCollector):
    """
    Collects NSE (National Stock Exchange) announcements, corporate actions,
    and market data from official NSE sources.
    """
    
    def __init__(self):
        super().__init__("NSE", source_credibility=0.98)
        self.base_url = "https://www.nseindia.com"
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch NSE announcements and corporate actions"""
        articles = []
        
        try:
            # Fetch from NSE Circulars
            circulars_url = f"{self.base_url}/regulations/rules"
            logger.info("Fetching NSE circulars")
            
            response = requests.get(circulars_url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Parse circulars and announcements
            for item in soup.find_all(['tr', 'li'], limit=50):
                link = item.find('a')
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
                        logger.debug(f"Error parsing NSE item: {str(e)}")
                        continue
        
        except Exception as e:
            logger.error(f"Error fetching NSE data: {str(e)}")
        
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


class SEBICollector(BaseCollector):
    """
    Collects SEBI (Securities and Exchange Board of India) circulars,
    regulations, and official announcements.
    """
    
    def __init__(self):
        super().__init__("SEBI", source_credibility=0.99)
        self.base_url = "https://www.sebi.gov.in"
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch SEBI circulars and announcements"""
        articles = []
        
        try:
            # Fetch from SEBI Press Releases
            press_url = f"{self.base_url}/sebiweb/home/list/dir_circulars_data/1"
            logger.info("Fetching SEBI circulars")
            
            response = requests.get(press_url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Parse circulars
            for item in soup.find_all('a', limit=50):
                try:
                    article = {
                        "title": item.get_text(strip=True),
                        "url": self._build_absolute_url(item.get('href', '')),
                        "published_at": datetime.utcnow(),
                        "content": item.get_text(strip=True)
                    }
                    if article["url"] and article["title"]:
                        articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing SEBI item: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching SEBI data: {str(e)}")
        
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


class RBICollector(BaseCollector):
    """
    Collects RBI (Reserve Bank of India) press releases, monetary policy,
    and official announcements.
    """
    
    def __init__(self):
        super().__init__("RBI", source_credibility=0.99)
        self.base_url = "https://www.rbi.org.in"
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch RBI press releases and announcements"""
        articles = []
        
        try:
            # Fetch from RBI Press Releases
            press_url = f"{self.base_url}/Scripts/PressReleasesByYear.aspx"
            logger.info("Fetching RBI press releases")
            
            response = requests.get(press_url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Parse press releases
            for item in soup.find_all('a', limit=50):
                try:
                    href = item.get('href', '')
                    if 'press' in href.lower():
                        article = {
                            "title": item.get_text(strip=True),
                            "url": self._build_absolute_url(href),
                            "published_at": datetime.utcnow(),
                            "content": item.get_text(strip=True)
                        }
                        if article["url"] and article["title"]:
                            articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing RBI item: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching RBI data: {str(e)}")
        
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
