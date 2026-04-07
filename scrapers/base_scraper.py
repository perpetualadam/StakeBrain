"""
Base scraper class for StakeBrain.
Provides common functionality for web scraping with rate limiting and error handling.
"""

import time
import random
import logging
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
import json

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Base class for all scrapers."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize base scraper.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.scraping_config = config.get('scraping', {})
        
        # Rate limiting
        self.request_delay = self.scraping_config.get('request_delay', 1.0)
        self.max_retries = self.scraping_config.get('max_retries', 3)
        self.timeout = self.scraping_config.get('timeout', 30)
        
        # User agent rotation
        self.use_user_agent_rotation = self.scraping_config.get('user_agents_rotation', True)
        if self.use_user_agent_rotation:
            self.ua = UserAgent()
        
        # Session for connection pooling
        self.session = requests.Session()
        self._setup_session()
        
        # Last request time for rate limiting
        self.last_request_time = 0
        
        logger.info(f"Initialized {self.__class__.__name__}")
    
    def _setup_session(self) -> None:
        """Setup requests session with headers and configuration."""
        headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        if self.use_user_agent_rotation:
            headers['User-Agent'] = self.ua.random
        else:
            headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        
        self.session.headers.update(headers)
    
    def _rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.request_delay:
            sleep_time = self.request_delay - time_since_last
            # Add small random variation to avoid detection
            sleep_time += random.uniform(0, 0.5)
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """
        Make HTTP request with rate limiting and retry logic.
        
        Args:
            url: URL to request
            method: HTTP method
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object or None if failed
        """
        self._rate_limit()
        
        for attempt in range(self.max_retries):
            try:
                # Rotate user agent if enabled
                if self.use_user_agent_rotation:
                    self.session.headers['User-Agent'] = self.ua.random
                
                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=self.timeout,
                    **kwargs
                )
                
                response.raise_for_status()
                logger.debug(f"Successfully fetched: {url}")
                return response
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                
                if attempt < self.max_retries - 1:
                    # Exponential backoff
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(wait_time)
                else:
                    logger.error(f"All retry attempts failed for: {url}")
                    return None
        
        return None
    
    def _parse_html(self, html_content: str) -> Optional[BeautifulSoup]:
        """
        Parse HTML content with BeautifulSoup.
        
        Args:
            html_content: HTML string to parse
            
        Returns:
            BeautifulSoup object or None if parsing failed
        """
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            return soup
        except Exception as e:
            logger.error(f"HTML parsing failed: {e}")
            return None
    
    def _extract_json_from_script(self, soup: BeautifulSoup, script_pattern: str) -> Optional[Dict]:
        """
        Extract JSON data from script tags.
        
        Args:
            soup: BeautifulSoup object
            script_pattern: Pattern to search for in script content
            
        Returns:
            Parsed JSON data or None
        """
        try:
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and script_pattern in script.string:
                    # Extract JSON from script content
                    content = script.string
                    start_idx = content.find('{')
                    end_idx = content.rfind('}') + 1
                    
                    if start_idx != -1 and end_idx > start_idx:
                        json_str = content[start_idx:end_idx]
                        return json.loads(json_str)
            
            return None
            
        except Exception as e:
            logger.error(f"JSON extraction failed: {e}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace and normalize
        cleaned = ' '.join(text.strip().split())
        return cleaned
    
    def _parse_odds(self, odds_str: str) -> Optional[float]:
        """
        Parse odds string to float.
        
        Args:
            odds_str: Odds string (e.g., "2.50", "5/2", "150")
            
        Returns:
            Decimal odds or None if parsing failed
        """
        try:
            odds_str = odds_str.strip()
            
            # Handle decimal odds
            if '.' in odds_str:
                return float(odds_str)
            
            # Handle fractional odds (e.g., "5/2")
            if '/' in odds_str:
                numerator, denominator = odds_str.split('/')
                decimal_odds = (float(numerator) / float(denominator)) + 1
                return round(decimal_odds, 2)
            
            # Handle American odds (e.g., "+150", "-200")
            if odds_str.startswith(('+', '-')):
                american_odds = int(odds_str)
                if american_odds > 0:
                    decimal_odds = (american_odds / 100) + 1
                else:
                    decimal_odds = (100 / abs(american_odds)) + 1
                return round(decimal_odds, 2)
            
            # Try as decimal
            return float(odds_str)
            
        except (ValueError, ZeroDivisionError) as e:
            logger.warning(f"Could not parse odds: {odds_str} - {e}")
            return None
    
    def _validate_data(self, data: Dict[str, Any], required_fields: List[str]) -> bool:
        """
        Validate that data contains required fields.
        
        Args:
            data: Data dictionary to validate
            required_fields: List of required field names
            
        Returns:
            True if all required fields are present
        """
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing required field: {field}")
                return False
        
        return True
    
    @abstractmethod
    def get_upcoming_fixtures(self) -> List[Dict[str, Any]]:
        """
        Get upcoming fixtures for the sport.
        
        Returns:
            List of fixture dictionaries
        """
        pass
    
    @abstractmethod
    def get_odds(self) -> List[Dict[str, Any]]:
        """
        Get odds data for fixtures.
        
        Returns:
            List of odds dictionaries
        """
        pass
    
    @abstractmethod
    def get_match_statistics(self) -> List[Dict[str, Any]]:
        """
        Get match statistics.
        
        Returns:
            List of statistics dictionaries
        """
        pass
    
    def close(self) -> None:
        """Close the scraper session."""
        if self.session:
            self.session.close()
            logger.info(f"Closed {self.__class__.__name__} session")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
