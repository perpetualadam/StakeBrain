"""
Greyhound Stats Scraper for StakeBrain.
Scrapes greyhound statistics from greyhoundstats.co.uk including speed ratings,
weight data, and going (track condition) performance.
"""

import time
import logging
import re
from typing import Dict, List, Any, Optional
from urllib.parse import urljoin, quote
import requests
from bs4 import BeautifulSoup

from scrapers.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class GreyhoundStatsScraper(BaseScraper):
    """Scraper for greyhound statistics from greyhoundstats.co.uk."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize greyhound stats scraper."""
        super().__init__(config)
        
        self.base_url = "https://greyhoundstats.co.uk"
        self.search_url = f"{self.base_url}/complete_runner_stats.php"
        
        # Scraping parameters
        self.request_delay = 2.0  # Be respectful to the site
        self.max_retries = 3
        
        logger.info("Greyhound Stats scraper initialized")
    
    def search_greyhound(self, greyhound_name: str) -> Optional[str]:
        """
        Search for a greyhound and return the profile URL.
        
        Args:
            greyhound_name: Name of the greyhound to search for
            
        Returns:
            URL to the greyhound's profile page, or None if not found
        """
        try:
            # Respect rate limiting
            self._rate_limit()
            
            # Prepare search data (using correct parameter name from form)
            search_data = {
                'dogref': greyhound_name
            }

            logger.info(f"Searching for greyhound: {greyhound_name}")

            # Try POST request first (form submission)
            response = self.session.post(
                self.search_url,
                data=search_data,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check if this page contains results for the greyhound
            response_text = response.text.lower()

            # Look for "Results for [greyhound name]" pattern
            if 'results for' in response_text and greyhound_name.lower() in response_text:
                logger.info(f"Found results page for: {greyhound_name}")
                return response.url

            # Look for greyhound profile links (alternative approach)
            profile_links = soup.find_all('a', href=re.compile(r'/greyhound/'))

            for link in profile_links:
                link_text = link.get_text(strip=True).lower()
                if greyhound_name.lower() in link_text:
                    profile_url = urljoin(self.base_url, link['href'])
                    logger.info(f"Found profile URL: {profile_url}")
                    return profile_url

            # Alternative: look for any links containing the greyhound name
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                if greyhound_name.lower().replace(' ', '') in link.get_text(strip=True).lower().replace(' ', ''):
                    href = link['href']
                    if '/greyhound/' in href or 'profile' in href:
                        profile_url = urljoin(self.base_url, href)
                        logger.info(f"Found alternative profile URL: {profile_url}")
                        return profile_url

            logger.warning(f"No profile found for greyhound: {greyhound_name}")
            return None
            
        except Exception as e:
            logger.error(f"Error searching for greyhound {greyhound_name}: {e}")
            return None
    
    def scrape_greyhound_stats(self, greyhound_name: str) -> Optional[Dict[str, Any]]:
        """
        Scrape comprehensive statistics for a greyhound.
        
        Args:
            greyhound_name: Name of the greyhound
            
        Returns:
            Dictionary containing greyhound statistics, or None if not found
        """
        try:
            # First, search for the greyhound
            profile_url = self.search_greyhound(greyhound_name)
            if not profile_url:
                return None
            
            # Scrape the profile page
            return self._scrape_profile_page(profile_url, greyhound_name)
            
        except Exception as e:
            logger.error(f"Error scraping stats for {greyhound_name}: {e}")
            return None
    
    def _scrape_profile_page(self, profile_url: str, greyhound_name: str) -> Dict[str, Any]:
        """
        Scrape the greyhound's profile page for statistics.

        Args:
            profile_url: URL to the greyhound's profile page (may be search results page)
            greyhound_name: Name of the greyhound

        Returns:
            Dictionary containing greyhound statistics
        """
        # Check if this is the search results URL (already have the data)
        if 'complete_runner_stats.php' in profile_url:
            # We already have the search results, need to re-fetch with same parameters
            logger.info(f"Re-fetching search results for data extraction: {greyhound_name}")

            # Respect rate limiting
            self._rate_limit()

            search_data = {'dogref': greyhound_name}
            response = self.session.post(
                self.search_url,
                data=search_data,
                timeout=self.timeout
            )
        else:
            # This is a separate profile page
            # Respect rate limiting
            self._rate_limit()

            logger.info(f"Scraping profile page: {profile_url}")

            response = self.session.get(
                profile_url,
                timeout=self.timeout
            )
        
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Initialize stats dictionary
        stats = {
            'name': greyhound_name,
            'profile_url': profile_url,
            'speed_ratings': {},
            'weight_data': {},
            'going_performance': {},
            'distance_performance': {},
            'recent_form': [],
            'career_stats': {},
            'scraped_at': time.time()
        }
        
        # Extract basic information
        stats.update(self._extract_basic_info(soup))
        
        # Extract speed ratings
        stats['speed_ratings'] = self._extract_speed_ratings(soup)
        
        # Extract weight data
        stats['weight_data'] = self._extract_weight_data(soup)
        
        # Extract going performance
        stats['going_performance'] = self._extract_going_performance(soup)

        # Extract distance performance
        stats['distance_performance'] = self._extract_distance_performance(soup)

        # Extract recent form
        stats['recent_form'] = self._extract_recent_form(soup)
        
        # Extract career statistics
        stats['career_stats'] = self._extract_career_stats(soup)
        
        logger.info(f"Successfully scraped stats for {greyhound_name}")
        return stats
    
    def _extract_basic_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract basic greyhound information."""
        info = {}
        
        try:
            # Look for common patterns in greyhound profile pages
            # Age, sex, trainer, etc.
            
            # Try to find age
            age_pattern = re.compile(r'(\d+)\s*years?\s*old|age[:\s]*(\d+)', re.IGNORECASE)
            age_text = soup.get_text()
            age_match = age_pattern.search(age_text)
            if age_match:
                info['age'] = int(age_match.group(1) or age_match.group(2))
            
            # Try to find sex
            sex_pattern = re.compile(r'\b(dog|bitch)\b', re.IGNORECASE)
            sex_match = sex_pattern.search(age_text)
            if sex_match:
                info['sex'] = sex_match.group(1).lower()
            
            # Try to find trainer
            trainer_elements = soup.find_all(text=re.compile(r'trainer', re.IGNORECASE))
            for element in trainer_elements:
                parent = element.parent
                if parent:
                    next_text = parent.find_next(text=True)
                    if next_text and len(next_text.strip()) > 2:
                        info['trainer'] = next_text.strip()
                        break
            
        except Exception as e:
            logger.warning(f"Error extracting basic info: {e}")
        
        return info
    
    def _extract_speed_ratings(self, soup: BeautifulSoup) -> Dict[str, float]:
        """Extract speed ratings by distance."""
        speed_ratings = {}
        
        try:
            # Look for speed rating tables or sections
            # Common patterns: "Speed Rating", "SR", numbers followed by "m"
            
            # Find tables that might contain speed ratings
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        # Look for distance and rating patterns
                        for i, cell in enumerate(cells[:-1]):
                            cell_text = cell.get_text(strip=True)
                            
                            # Check if this looks like a distance (e.g., "500m", "480m")
                            distance_match = re.match(r'(\d+)m?', cell_text)
                            if distance_match:
                                distance = int(distance_match.group(1))
                                
                                # Look for rating in next cell
                                next_cell = cells[i + 1]
                                rating_text = next_cell.get_text(strip=True)
                                rating_match = re.match(r'(\d+\.?\d*)', rating_text)
                                
                                if rating_match:
                                    rating = float(rating_match.group(1))
                                    speed_ratings[distance] = rating
            
            # Alternative: look for speed rating patterns in text
            text = soup.get_text()
            sr_pattern = re.compile(r'(\d+)m[:\s]*(\d+\.?\d*)', re.IGNORECASE)
            for match in sr_pattern.finditer(text):
                distance = int(match.group(1))
                rating = float(match.group(2))
                if 200 <= distance <= 1000 and 10 <= rating <= 100:  # Reasonable ranges
                    speed_ratings[distance] = rating
            
        except Exception as e:
            logger.warning(f"Error extracting speed ratings: {e}")
        
        return speed_ratings
    
    def _extract_weight_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract weight information."""
        weight_data = {}
        
        try:
            # Look for weight patterns
            text = soup.get_text()
            
            # Common weight patterns: "32.5kg", "32kg", "Weight: 32.5"
            weight_pattern = re.compile(r'(?:weight[:\s]*)?(\d+\.?\d*)\s*kg', re.IGNORECASE)
            weight_matches = weight_pattern.findall(text)
            
            if weight_matches:
                weights = [float(w) for w in weight_matches if 20 <= float(w) <= 50]  # Reasonable range
                if weights:
                    weight_data['current_weight'] = weights[-1]  # Most recent
                    weight_data['avg_weight'] = sum(weights) / len(weights)
                    weight_data['weight_range'] = {'min': min(weights), 'max': max(weights)}
            
        except Exception as e:
            logger.warning(f"Error extracting weight data: {e}")
        
        return weight_data
    
    def _extract_going_performance(self, soup: BeautifulSoup) -> Dict[str, Dict[str, Any]]:
        """Extract performance by going (track condition)."""
        going_performance = {}
        
        try:
            # Common going types: Fast, Good, Slow, Heavy
            going_types = ['fast', 'good', 'slow', 'heavy']
            
            for going in going_types:
                # Look for performance stats by going
                going_pattern = re.compile(rf'{going}[:\s]*(\d+)-(\d+)-(\d+)', re.IGNORECASE)
                text = soup.get_text()
                
                match = going_pattern.search(text)
                if match:
                    wins, places, runs = map(int, match.groups())
                    going_performance[going] = {
                        'wins': wins,
                        'places': places,
                        'runs': runs,
                        'win_rate': wins / runs if runs > 0 else 0,
                        'place_rate': places / runs if runs > 0 else 0
                    }
            
        except Exception as e:
            logger.warning(f"Error extracting going performance: {e}")
        
        return going_performance
    
    def _extract_distance_performance(self, soup: BeautifulSoup) -> Dict[int, Dict[str, Any]]:
        """Extract performance by distance."""
        distance_performance = {}
        
        try:
            # Look for distance-specific performance
            distances = [380, 400, 450, 480, 500, 525, 550, 575, 600, 650, 700, 750, 800]
            
            for distance in distances:
                # Pattern: "500m: 5-3-12" (wins-places-runs)
                distance_pattern = re.compile(rf'{distance}m?[:\s]*(\d+)-(\d+)-(\d+)', re.IGNORECASE)
                text = soup.get_text()
                
                match = distance_pattern.search(text)
                if match:
                    wins, places, runs = map(int, match.groups())
                    distance_performance[distance] = {
                        'wins': wins,
                        'places': places,
                        'runs': runs,
                        'win_rate': wins / runs if runs > 0 else 0,
                        'place_rate': places / runs if runs > 0 else 0
                    }
            
        except Exception as e:
            logger.warning(f"Error extracting distance performance: {e}")
        
        return distance_performance
    
    def _extract_recent_form(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract recent race form from the race data table."""
        recent_form = []

        try:
            # Look for the main race data table
            # Expected columns: Date, Track, Trap, Dog, Grade, Distance, SP, Finish, Sectional, Actual Time, Going, Calc. Time, Rating, Trainer, Video

            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')

                if len(rows) < 2:
                    continue

                # Check if this is the race data table
                header_row = rows[0]
                header_cells = header_row.find_all(['th', 'td'])
                header_text = [cell.get_text(strip=True) for cell in header_cells]

                # Look for race data table headers
                if len(header_text) > 10 and 'Date' in header_text and 'Track' in header_text and 'Finish' in header_text:
                    logger.info(f"Found race data table with {len(rows)-1} races")

                    # Extract race data (skip header and average row)
                    for row in rows[1:]:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 10:  # Ensure we have enough columns
                            cell_texts = [cell.get_text(strip=True) for cell in cells]

                            # Skip the "AVERAGE" row
                            if cell_texts[0].upper() == 'AVERAGE':
                                continue

                            try:
                                # Basic data extraction
                                race_data = {
                                    'date': cell_texts[0] if len(cell_texts) > 0 else '',
                                    'track': cell_texts[1] if len(cell_texts) > 1 else '',
                                    'trap': cell_texts[2] if len(cell_texts) > 2 else '',
                                    'grade': cell_texts[4] if len(cell_texts) > 4 else '',
                                    'distance': cell_texts[5] if len(cell_texts) > 5 else '',
                                    'sp': cell_texts[6] if len(cell_texts) > 6 else '',
                                    'position': cell_texts[7] if len(cell_texts) > 7 else '',
                                    'sectional': cell_texts[8] if len(cell_texts) > 8 else '',
                                    'time': cell_texts[9] if len(cell_texts) > 9 else '',
                                    'going': cell_texts[10] if len(cell_texts) > 10 else '',
                                    'calc_time': cell_texts[11] if len(cell_texts) > 11 else '',
                                    'rating': cell_texts[12] if len(cell_texts) > 12 else '',
                                    'trainer': cell_texts[13] if len(cell_texts) > 13 else ''
                                }

                                # Only add if we have essential data
                                if race_data['date'] and race_data['track']:
                                    recent_form.append(race_data)

                            except (IndexError, ValueError) as e:
                                logger.warning(f"Error parsing race row: {e}")
                                continue

                    # Limit to most recent races (e.g., last 10)
                    recent_form = recent_form[:10]
                    break
            
        except Exception as e:
            logger.warning(f"Error extracting recent form: {e}")
        
        return recent_form
    
    def _extract_career_stats(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract career statistics from the summary table."""
        career_stats = {}

        try:
            # Look for the summary table with Runs, Wins, Win %
            tables = soup.find_all('table')

            for table in tables:
                rows = table.find_all('tr')
                if len(rows) >= 2:
                    # Check if this is the summary table
                    header_row = rows[0]
                    header_cells = header_row.find_all(['th', 'td'])
                    header_text = [cell.get_text(strip=True) for cell in header_cells]

                    # Look for Runs, Wins, Win % pattern
                    if len(header_text) >= 3 and 'Runs' in header_text and 'Wins' in header_text:
                        data_row = rows[1]
                        data_cells = data_row.find_all(['th', 'td'])
                        data_values = [cell.get_text(strip=True) for cell in data_cells]

                        if len(data_values) >= 3:
                            try:
                                runs = int(data_values[0])
                                wins = int(data_values[1])
                                win_pct_str = data_values[2].replace('%', '')
                                win_rate = float(win_pct_str) / 100.0 if win_pct_str else 0

                                career_stats = {
                                    'total_runs': runs,
                                    'total_wins': wins,
                                    'win_rate': win_rate,
                                    'total_places': 0,  # Not available in this format
                                    'place_rate': 0,    # Not available in this format
                                    'total_earnings': 0  # Not available in this format
                                }

                                logger.info(f"Extracted career stats: {runs} runs, {wins} wins, {win_rate:.1%} win rate")
                                break

                            except (ValueError, IndexError) as e:
                                logger.warning(f"Error parsing career stats values: {e}")
                                continue
            
            # Look for earnings
            earnings_pattern = re.compile(r'[£$](\d+(?:,\d+)*)', re.IGNORECASE)
            page_text = soup.get_text()
            earnings_matches = earnings_pattern.findall(page_text)
            if earnings_matches:
                # Take the largest number as likely total earnings
                earnings = [int(e.replace(',', '')) for e in earnings_matches]
                career_stats['total_earnings'] = max(earnings)
            
        except Exception as e:
            logger.warning(f"Error extracting career stats: {e}")
        
        return career_stats

    def get_upcoming_fixtures(self) -> List[Dict[str, Any]]:
        """
        Get upcoming greyhound racing fixtures.

        Returns:
            List of fixture dictionaries
        """
        # This scraper focuses on greyhound stats, not fixtures
        # Return empty list as this is not the primary purpose
        return []

    def get_odds(self) -> List[Dict[str, Any]]:
        """
        Get odds data for greyhound races.

        Returns:
            List of odds dictionaries
        """
        # This scraper focuses on greyhound stats, not odds
        # Return empty list as this is not the primary purpose
        return []

    def get_match_statistics(self) -> List[Dict[str, Any]]:
        """
        Get greyhound race statistics.

        Returns:
            List of race statistics dictionaries
        """
        # This scraper focuses on individual greyhound stats
        # Return empty list as this is not the primary purpose
        return []


