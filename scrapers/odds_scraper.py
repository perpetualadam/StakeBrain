"""
Odds scraper for StakeBrain.
Scrapes odds from various free sources including OddsPortal.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import re
from urllib.parse import urljoin, urlparse

from scrapers.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class OddsPortalScraper(BaseScraper):
    """Scraper for OddsPortal odds data."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize OddsPortal scraper."""
        super().__init__(config)
        self.base_url = "https://www.oddsportal.com"
        self.sport_urls = {
            'soccer': '/soccer/',
            'tennis': '/tennis/',
            'greyhound': '/greyhound-racing/'
        }
    
    def get_upcoming_fixtures(self, sport: str = 'soccer', days_ahead: int = 3) -> List[Dict[str, Any]]:
        """
        Get upcoming fixtures from OddsPortal.
        
        Args:
            sport: Sport to scrape
            days_ahead: Number of days ahead to look
            
        Returns:
            List of fixture dictionaries
        """
        fixtures = []
        
        if sport not in self.sport_urls:
            logger.warning(f"Sport {sport} not supported")
            return fixtures
        
        try:
            # Get main sport page
            sport_url = urljoin(self.base_url, self.sport_urls[sport])
            response = self._make_request(sport_url)
            
            if not response:
                return fixtures
            
            soup = self._parse_html(response.text)
            if not soup:
                return fixtures
            
            # Extract fixtures from the page
            # Note: OddsPortal structure changes frequently, this is a simplified example
            fixture_elements = soup.find_all('div', class_='table-main')
            
            for element in fixture_elements:
                try:
                    fixture_data = self._parse_fixture_element(element, sport)
                    if fixture_data:
                        fixtures.append(fixture_data)
                except Exception as e:
                    logger.warning(f"Error parsing fixture element: {e}")
                    continue
            
            logger.info(f"Scraped {len(fixtures)} fixtures for {sport}")
            
        except Exception as e:
            logger.error(f"Error scraping fixtures: {e}")
        
        return fixtures
    
    def get_odds(self, fixture_urls: List[str] = None) -> List[Dict[str, Any]]:
        """
        Get odds data for fixtures.
        
        Args:
            fixture_urls: List of fixture URLs to scrape
            
        Returns:
            List of odds dictionaries
        """
        odds_data = []
        
        if not fixture_urls:
            # Get recent fixture URLs
            fixture_urls = self._get_recent_fixture_urls()
        
        for url in fixture_urls:
            try:
                fixture_odds = self._scrape_fixture_odds(url)
                odds_data.extend(fixture_odds)
                
            except Exception as e:
                logger.warning(f"Error scraping odds from {url}: {e}")
                continue
        
        logger.info(f"Scraped odds for {len(odds_data)} markets")
        return odds_data
    
    def get_match_statistics(self) -> List[Dict[str, Any]]:
        """
        Get match statistics (limited on OddsPortal).
        
        Returns:
            List of statistics dictionaries
        """
        # OddsPortal has limited match statistics
        # This would be better implemented with FlashScore or similar
        return []
    
    def _parse_fixture_element(self, element, sport: str) -> Optional[Dict[str, Any]]:
        """
        Parse fixture element from HTML.
        
        Args:
            element: BeautifulSoup element
            sport: Sport type
            
        Returns:
            Fixture dictionary or None
        """
        try:
            # Extract team names (this is simplified - actual structure varies)
            teams_element = element.find('td', class_='name table-participant')
            if not teams_element:
                return None
            
            teams_text = self._clean_text(teams_element.get_text())
            
            # Parse teams based on sport
            if sport == 'soccer':
                if ' - ' in teams_text:
                    home_team, away_team = teams_text.split(' - ', 1)
                else:
                    return None
                
                fixture_data = {
                    'home_team': home_team.strip(),
                    'away_team': away_team.strip(),
                    'sport': sport
                }
            
            elif sport == 'tennis':
                if ' - ' in teams_text:
                    player1, player2 = teams_text.split(' - ', 1)
                else:
                    return None
                
                fixture_data = {
                    'player1_name': player1.strip(),
                    'player2_name': player2.strip(),
                    'sport': sport
                }
            
            else:
                return None
            
            # Extract time
            time_element = element.find('td', class_='table-time')
            if time_element:
                time_text = self._clean_text(time_element.get_text())
                start_time = self._parse_time(time_text)
                if start_time:
                    fixture_data['start_time'] = start_time
            
            # Extract fixture URL for odds scraping
            link_element = element.find('a')
            if link_element and link_element.get('href'):
                fixture_data['odds_url'] = urljoin(self.base_url, link_element['href'])
            
            return fixture_data
            
        except Exception as e:
            logger.warning(f"Error parsing fixture element: {e}")
            return None
    
    def _parse_time(self, time_text: str) -> Optional[datetime]:
        """
        Parse time string to datetime.
        
        Args:
            time_text: Time string from website
            
        Returns:
            Datetime object or None
        """
        try:
            # Handle various time formats
            # This is simplified - real implementation would handle more formats
            
            if ':' in time_text:
                # Format like "15:30"
                time_parts = time_text.split(':')
                if len(time_parts) == 2:
                    hour = int(time_parts[0])
                    minute = int(time_parts[1])
                    
                    # Assume today if time is in future, tomorrow if past
                    now = datetime.now()
                    match_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    
                    if match_time < now:
                        match_time += timedelta(days=1)
                    
                    return match_time
            
            return None
            
        except (ValueError, IndexError) as e:
            logger.warning(f"Could not parse time: {time_text} - {e}")
            return None
    
    def _get_recent_fixture_urls(self) -> List[str]:
        """
        Get URLs of recent fixtures for odds scraping.
        
        Returns:
            List of fixture URLs
        """
        urls = []
        
        for sport in ['soccer', 'tennis']:
            try:
                fixtures = self.get_upcoming_fixtures(sport)
                for fixture in fixtures:
                    if 'odds_url' in fixture:
                        urls.append(fixture['odds_url'])
                        
            except Exception as e:
                logger.warning(f"Error getting fixture URLs for {sport}: {e}")
        
        return urls[:20]  # Limit to avoid overwhelming the site
    
    def _scrape_fixture_odds(self, fixture_url: str) -> List[Dict[str, Any]]:
        """
        Scrape odds for a specific fixture.
        
        Args:
            fixture_url: URL of the fixture page
            
        Returns:
            List of odds dictionaries
        """
        odds_data = []
        
        try:
            response = self._make_request(fixture_url)
            if not response:
                return odds_data
            
            soup = self._parse_html(response.text)
            if not soup:
                return odds_data
            
            # Extract fixture ID from URL
            fixture_id = self._extract_fixture_id(fixture_url)
            
            # Find odds tables
            odds_tables = soup.find_all('div', class_='table-container')
            
            for table in odds_tables:
                try:
                    table_odds = self._parse_odds_table(table, fixture_id)
                    odds_data.extend(table_odds)
                except Exception as e:
                    logger.warning(f"Error parsing odds table: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Error scraping fixture odds: {e}")
        
        return odds_data
    
    def _extract_fixture_id(self, url: str) -> str:
        """
        Extract fixture ID from URL.
        
        Args:
            url: Fixture URL
            
        Returns:
            Fixture ID string
        """
        # Extract ID from URL pattern
        # This is simplified - real implementation would be more robust
        parts = url.split('/')
        for part in reversed(parts):
            if part and part.isdigit():
                return part
        
        return url.split('/')[-1]  # Fallback
    
    def _parse_odds_table(self, table_element, fixture_id: str) -> List[Dict[str, Any]]:
        """
        Parse odds from a table element.
        
        Args:
            table_element: BeautifulSoup table element
            fixture_id: Fixture identifier
            
        Returns:
            List of odds dictionaries
        """
        odds_data = []
        
        try:
            # Find market type
            market_header = table_element.find('h2')
            market_type = 'unknown'
            if market_header:
                market_text = self._clean_text(market_header.get_text())
                market_type = self._normalize_market_type(market_text)
            
            # Find odds rows
            odds_rows = table_element.find_all('tr', class_='lo')
            
            for row in odds_rows:
                try:
                    row_odds = self._parse_odds_row(row, fixture_id, market_type)
                    if row_odds:
                        odds_data.append(row_odds)
                except Exception as e:
                    logger.warning(f"Error parsing odds row: {e}")
                    continue
            
        except Exception as e:
            logger.warning(f"Error parsing odds table: {e}")
        
        return odds_data
    
    def _parse_odds_row(self, row_element, fixture_id: str, market_type: str) -> Optional[Dict[str, Any]]:
        """
        Parse individual odds row.
        
        Args:
            row_element: BeautifulSoup row element
            fixture_id: Fixture identifier
            market_type: Market type
            
        Returns:
            Odds dictionary or None
        """
        try:
            # Extract bookmaker name
            bookmaker_cell = row_element.find('td', class_='name')
            if not bookmaker_cell:
                return None
            
            bookmaker = self._clean_text(bookmaker_cell.get_text())
            
            # Extract odds values
            odds_cells = row_element.find_all('td', class_='odds')
            
            if market_type == '1x2' and len(odds_cells) >= 3:
                # Home, Draw, Away odds
                home_odds = self._parse_odds(odds_cells[0].get_text())
                draw_odds = self._parse_odds(odds_cells[1].get_text())
                away_odds = self._parse_odds(odds_cells[2].get_text())
                
                odds_data = []
                if home_odds:
                    odds_data.append({
                        'fixture_id': fixture_id,
                        'bookmaker': bookmaker,
                        'market_type': market_type,
                        'selection': 'home',
                        'odds': home_odds,
                        'timestamp': datetime.now()
                    })
                
                if draw_odds:
                    odds_data.append({
                        'fixture_id': fixture_id,
                        'bookmaker': bookmaker,
                        'market_type': market_type,
                        'selection': 'draw',
                        'odds': draw_odds,
                        'timestamp': datetime.now()
                    })
                
                if away_odds:
                    odds_data.append({
                        'fixture_id': fixture_id,
                        'bookmaker': bookmaker,
                        'market_type': market_type,
                        'selection': 'away',
                        'odds': away_odds,
                        'timestamp': datetime.now()
                    })
                
                return odds_data[0] if odds_data else None
            
        except Exception as e:
            logger.warning(f"Error parsing odds row: {e}")
        
        return None
    
    def _normalize_market_type(self, market_text: str) -> str:
        """
        Normalize market type text.
        
        Args:
            market_text: Raw market text
            
        Returns:
            Normalized market type
        """
        market_text = market_text.lower()
        
        if '1x2' in market_text or 'match result' in market_text:
            return '1x2'
        elif 'over/under' in market_text or 'total goals' in market_text:
            return 'over_under'
        elif 'both teams to score' in market_text:
            return 'btts'
        elif 'handicap' in market_text:
            return 'handicap'
        else:
            return 'other'
