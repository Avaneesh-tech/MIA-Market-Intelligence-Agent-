import requests
import json
from datetime import datetime
from typing import List
from collectors.base import BaseCollector
from core.logger import logger
from bs4 import BeautifulSoup

class FIIDIICollector(BaseCollector):
    """
    Collects Foreign Institutional Investor (FII) and Domestic Institutional Investor (DII)
    flow data from market sources and official releases.
    """
    
    def __init__(self):
        super().__init__("FII_DII_Flows", source_credibility=0.90)
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch FII/DII flow data from various sources"""
        articles = []
        
        try:
            # Primary source: NSE FII flow data
            articles.extend(self._fetch_nse_fii_data())
        except Exception as e:
            logger.error(f"Error fetching FII/DII data: {str(e)}")
        
        return articles
    
    def _fetch_nse_fii_data(self) -> List[dict]:
        """Fetch FII flow data from NSE"""
        articles = []
        
        try:
            url = "https://www.nseindia.com/all-report/fii_dii_activity.html"
            logger.info("Fetching NSE FII/DII data")
            
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract FII/DII data tables
            tables = soup.find_all('table')
            
            for table in tables:
                try:
                    rows = table.find_all('tr')
                    content_parts = []
                    
                    for row in rows:
                        cols = row.find_all(['td', 'th'])
                        if cols:
                            content_parts.append(" | ".join([col.get_text(strip=True) for col in cols]))
                    
                    if content_parts:
                        article = {
                            "title": "NSE FII/DII Flow Update",
                            "url": url,
                            "published_at": datetime.utcnow(),
                            "content": "\n".join(content_parts)
                        }
                        articles.append(article)
                
                except Exception as e:
                    logger.debug(f"Error parsing FII/DII table: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching NSE FII data: {str(e)}")
        
        return articles


class CommodityCollector(BaseCollector):
    """
    Collects commodity market data, prices, and news for crude oil,
    natural gas, gold, and agricultural commodities.
    """
    
    def __init__(self):
        super().__init__("Commodity_Markets", source_credibility=0.85)
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch commodity market data"""
        articles = []
        
        # Fetch from multiple sources
        articles.extend(self._fetch_mcx_data())
        articles.extend(self._fetch_ncdex_data())
        
        return articles
    
    def _fetch_mcx_data(self) -> List[dict]:
        """Fetch MCX (Multi Commodity Exchange) data"""
        articles = []
        
        try:
            url = "https://www.mcxindia.com"
            logger.info("Fetching MCX commodity data")
            
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract commodity updates
            for item in soup.find_all(['div', 'tr'], limit=30):
                try:
                    text = item.get_text(strip=True)
                    if len(text) > 20 and any(
                        keyword in text.lower() 
                        for keyword in ['crude', 'gold', 'natural gas', 'silver', 'commodity']
                    ):
                        article = {
                            "title": text[:100],
                            "url": url,
                            "published_at": datetime.utcnow(),
                            "content": text
                        }
                        articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing MCX item: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching MCX data: {str(e)}")
        
        return articles
    
    def _fetch_ncdex_data(self) -> List[dict]:
        """Fetch NCDEX (National Commodity & Derivatives Exchange) data"""
        articles = []
        
        try:
            url = "https://www.ncdex.com"
            logger.info("Fetching NCDEX agricultural commodity data")
            
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract agricultural commodity updates
            for item in soup.find_all(['div', 'tr'], limit=30):
                try:
                    text = item.get_text(strip=True)
                    if len(text) > 20 and any(
                        keyword in text.lower()
                        for keyword in ['wheat', 'cotton', 'spices', 'agricultural', 'commodity']
                    ):
                        article = {
                            "title": text[:100],
                            "url": url,
                            "published_at": datetime.utcnow(),
                            "content": text
                        }
                        articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing NCDEX item: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching NCDEX data: {str(e)}")
        
        return articles


class EarningsCollector(BaseCollector):
    """
    Collects corporate earnings announcements, quarterly results,
    and financial performance updates from NSE/BSE companies.
    """
    
    def __init__(self):
        super().__init__("Corporate_Earnings", source_credibility=0.92)
        self.timeout = 10
    
    def fetch_data(self) -> List[dict]:
        """Fetch corporate earnings data"""
        articles = []
        
        try:
            # Fetch from BSE corporate announcements
            articles.extend(self._fetch_bse_earnings())
            # Fetch from NSE announcements
            articles.extend(self._fetch_nse_earnings())
        except Exception as e:
            logger.error(f"Error fetching earnings data: {str(e)}")
        
        return articles
    
    def _fetch_bse_earnings(self) -> List[dict]:
        """Fetch BSE corporate announcements"""
        articles = []
        
        try:
            url = "https://www.bseindia.com/corporates/AnnouncementDefault.aspx"
            logger.info("Fetching BSE corporate announcements")
            
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract earnings announcements
            for item in soup.find_all('a', limit=50):
                try:
                    href = item.get('href', '')
                    text = item.get_text(strip=True)
                    
                    if any(keyword in text.lower() for keyword in ['result', 'earnings', 'profit', 'quarterly', 'q']):
                        article = {
                            "title": text,
                            "url": self._build_url(href, "https://www.bseindia.com"),
                            "published_at": datetime.utcnow(),
                            "content": text
                        }
                        if article["url"]:
                            articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing BSE earnings: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching BSE earnings: {str(e)}")
        
        return articles
    
    def _fetch_nse_earnings(self) -> List[dict]:
        """Fetch NSE corporate announcements"""
        articles = []
        
        try:
            url = "https://www.nseindia.com/corporates/corpaction/corporate_action.html"
            logger.info("Fetching NSE corporate announcements")
            
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract earnings announcements
            for item in soup.find_all('a', limit=50):
                try:
                    href = item.get('href', '')
                    text = item.get_text(strip=True)
                    
                    if any(keyword in text.lower() for keyword in ['result', 'earnings', 'profit', 'quarterly', 'dividend']):
                        article = {
                            "title": text,
                            "url": self._build_url(href, "https://www.nseindia.com"),
                            "published_at": datetime.utcnow(),
                            "content": text
                        }
                        if article["url"]:
                            articles.append(article)
                except Exception as e:
                    logger.debug(f"Error parsing NSE earnings: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching NSE earnings: {str(e)}")
        
        return articles
    
    @staticmethod
    def _build_url(href: str, base_url: str) -> str:
        """Build absolute URL"""
        if not href:
            return ""
        if href.startswith('http'):
            return href
        if href.startswith('/'):
            return f"{base_url}{href}"
        return f"{base_url}/{href}"
