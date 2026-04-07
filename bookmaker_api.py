#!/usr/bin/env python3
"""
Bookmaker API Integration for StakeBrain Enhancement #4
Integrates with The Odds API to provide real bookmaker odds data.
"""

import sys
import time
import json
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BookmakerAPI:
    """Integration with The Odds API for real bookmaker odds."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the Bookmaker API client."""
        self.config = load_config()
        self.api_key = api_key or self.config.get('odds_api', {}).get('api_key')
        self.base_url = "https://api.the-odds-api.com/v4"
        
        # Rate limiting
        self.rate_limit_delay = 2.0  # 2 seconds between requests
        self.last_request_time = 0
        
        # Sport mappings from our system to The Odds API
        self.sport_mappings = {
            # Soccer competitions
            'Premier League': 'soccer_epl',
            'Bundesliga': 'soccer_germany_bundesliga',
            'La Liga': 'soccer_spain_la_liga',
            'Serie A': 'soccer_italy_serie_a',
            'Ligue 1': 'soccer_france_ligue_one',
            'UEFA Champions League': 'soccer_uefa_champs_league',
            'Eredivisie': 'soccer_netherlands_eredivisie',
            'Primeira Liga': 'soccer_portugal_primeira_liga',
            'Championship': 'soccer_efl_champ',
            'Campeonato Brasileiro Série A': 'soccer_brazil_campeonato',
            
            # Tennis tournaments
            'ATP Masters 1000 Shanghai': 'tennis_atp_shanghai_masters',
            'ATP 500 Vienna': 'tennis_atp_vienna',
            'ATP 500 Basel': 'tennis_atp_basel',
            'ATP Masters 1000 Paris': 'tennis_atp_paris_masters',
            'ATP Finals': 'tennis_atp_finals'
        }
        
        # Bookmaker regions for odds comparison
        self.regions = ['us', 'uk', 'eu']  # US, UK, European bookmakers
        
        # Initialize database connection
        self.db = StakeBrainDB("data/stakebrain_production.db")
        
        logger.info("BookmakerAPI initialized with The Odds API integration")
    
    def _respect_rate_limit(self):
        """Ensure we don't exceed API rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last
            time.sleep(sleep_time)
        self.last_request_time = time.time()
    
    def _make_api_request(self, endpoint: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Make a request to The Odds API with rate limiting."""
        if not self.api_key:
            logger.warning("No API key configured for The Odds API")
            return None
        
        self._respect_rate_limit()
        
        params['apiKey'] = self.api_key
        url = f"{self.base_url}/{endpoint}"
        
        try:
            response = requests.get(url, params=params, timeout=30)
            
            # Log rate limit info
            remaining = response.headers.get('x-requests-remaining', 'unknown')
            used = response.headers.get('x-requests-used', 'unknown')
            last_cost = response.headers.get('x-requests-last', 'unknown')
            
            logger.info(f"API Request: {endpoint} | Remaining: {remaining} | Used: {used} | Cost: {last_cost}")
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                logger.warning("Rate limit exceeded, waiting longer...")
                time.sleep(10)
                return None
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except requests.RequestException as e:
            logger.error(f"API request error: {e}")
            return None
    
    def get_available_sports(self) -> List[Dict[str, Any]]:
        """Get list of available sports from The Odds API."""
        logger.info("Fetching available sports from The Odds API")
        
        data = self._make_api_request("sports", {})
        if data:
            # Filter for sports we support
            supported_sports = []
            for sport in data:
                if sport['key'] in self.sport_mappings.values():
                    supported_sports.append(sport)
            
            logger.info(f"Found {len(supported_sports)} supported sports")
            return supported_sports
        
        return []
    
    def get_odds_for_sport(self, sport_key: str, markets: List[str] = None) -> List[Dict[str, Any]]:
        """Get odds for a specific sport from multiple bookmakers."""
        if markets is None:
            markets = ['h2h']  # Default to head-to-head (moneyline) odds
        
        logger.info(f"Fetching odds for sport: {sport_key}")
        
        params = {
            'regions': ','.join(self.regions),
            'markets': ','.join(markets),
            'oddsFormat': 'decimal',
            'dateFormat': 'iso'
        }
        
        endpoint = f"sports/{sport_key}/odds"
        data = self._make_api_request(endpoint, params)
        
        if data:
            logger.info(f"Retrieved odds for {len(data)} events in {sport_key}")
            return data
        
        return []
    
    def get_odds_for_all_sports(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get odds for all supported sports."""
        logger.info("Fetching odds for all supported sports")
        
        all_odds = {}
        
        for league_name, sport_key in self.sport_mappings.items():
            try:
                odds_data = self.get_odds_for_sport(sport_key)
                if odds_data:
                    all_odds[league_name] = odds_data
                    logger.info(f"✅ {league_name}: {len(odds_data)} events")
                else:
                    logger.info(f"⚠️ {league_name}: No odds data available")
                
                # Small delay between sports to be conservative
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error fetching odds for {league_name}: {e}")
                continue
        
        logger.info(f"Completed odds collection for {len(all_odds)} sports")
        return all_odds
    
    def find_best_odds(self, event_odds: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Find the best odds across all bookmakers for an event."""
        best_odds = {}
        
        for bookmaker in event_odds:
            bookmaker_name = bookmaker.get('title', bookmaker.get('key', 'Unknown'))
            
            for market in bookmaker.get('markets', []):
                market_key = market['key']
                
                if market_key not in best_odds:
                    best_odds[market_key] = {}
                
                for outcome in market.get('outcomes', []):
                    selection = outcome['name']
                    odds = outcome['price']
                    
                    if selection not in best_odds[market_key] or odds > best_odds[market_key][selection]['odds']:
                        best_odds[market_key][selection] = {
                            'odds': odds,
                            'bookmaker': bookmaker_name,
                            'last_update': market.get('last_update')
                        }
        
        return best_odds
    
    def update_database_with_real_odds(self, all_odds_data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, int]:
        """Update database with real bookmaker odds."""
        logger.info("Updating database with real bookmaker odds")
        
        stats = {
            'events_processed': 0,
            'odds_updated': 0,
            'new_bookmakers': 0,
            'errors': 0
        }
        
        for league_name, events in all_odds_data.items():
            try:
                # Get league ID from database
                cursor = self.db.connection.execute(
                    "SELECT id FROM leagues WHERE name = ?", (league_name,)
                )
                league_result = cursor.fetchone()
                
                if not league_result:
                    logger.warning(f"League not found in database: {league_name}")
                    continue
                
                league_id = league_result[0]
                
                for event in events:
                    try:
                        stats['events_processed'] += 1
                        
                        # Find matching fixture in database
                        home_team = event['home_team']
                        away_team = event['away_team']
                        commence_time = event['commence_time']
                        
                        # Try to match fixture by teams and approximate time
                        cursor = self.db.connection.execute("""
                            SELECT f.id FROM fixtures f
                            JOIN teams h ON f.home_team_id = h.id
                            JOIN teams a ON f.away_team_id = a.id
                            WHERE f.league_id = ?
                            AND (h.name LIKE ? OR h.name LIKE ?)
                            AND (a.name LIKE ? OR a.name LIKE ?)
                            AND abs(julianday(f.start_time) - julianday(?)) < 1
                            LIMIT 1
                        """, (league_id, f"%{home_team}%", f"%{home_team.split()[-1]}%",
                              f"%{away_team}%", f"%{away_team.split()[-1]}%", commence_time))
                        
                        fixture_result = cursor.fetchone()
                        
                        if fixture_result:
                            fixture_id = fixture_result[0]
                            
                            # Process bookmaker odds
                            best_odds = self.find_best_odds(event.get('bookmakers', []))
                            
                            for market_key, selections in best_odds.items():
                                for selection, odds_info in selections.items():
                                    # Insert/update odds in database
                                    self.db.connection.execute("""
                                        INSERT OR REPLACE INTO odds 
                                        (fixture_id, bookmaker, market_type, selection, odds, timestamp, is_live)
                                        VALUES (?, ?, ?, ?, ?, ?, ?)
                                    """, (
                                        fixture_id,
                                        odds_info['bookmaker'],
                                        market_key,
                                        selection,
                                        odds_info['odds'],
                                        datetime.now().isoformat(),
                                        True
                                    ))
                                    
                                    stats['odds_updated'] += 1
                        
                    except Exception as e:
                        logger.error(f"Error processing event {event.get('id', 'unknown')}: {e}")
                        stats['errors'] += 1
                        continue
                
            except Exception as e:
                logger.error(f"Error processing league {league_name}: {e}")
                stats['errors'] += 1
                continue
        
        # Commit all changes
        self.db.connection.commit()
        
        logger.info(f"Database update complete: {stats}")
        return stats
    
    def run_full_odds_update(self) -> Dict[str, Any]:
        """Run a complete odds update cycle."""
        logger.info("🔄 Starting full bookmaker odds update")
        
        start_time = datetime.now()
        
        # Get odds from all supported sports
        all_odds = self.get_odds_for_all_sports()
        
        # Update database with real odds
        update_stats = self.update_database_with_real_odds(all_odds)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        results = {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_seconds': duration,
            'sports_processed': len(all_odds),
            'total_events': sum(len(events) for events in all_odds.values()),
            'update_stats': update_stats,
            'success': update_stats['errors'] == 0
        }
        
        logger.info(f"✅ Bookmaker odds update completed in {duration:.1f}s")
        return results

def main():
    """Main function for testing the BookmakerAPI."""
    print("🔗 BOOKMAKER API INTEGRATION TEST")
    print("=" * 60)
    
    # Initialize API (will use demo mode without API key)
    api = BookmakerAPI()
    
    # Test getting available sports
    print("1️⃣ Testing available sports...")
    sports = api.get_available_sports()
    print(f"   Found {len(sports)} supported sports")
    
    # Test getting odds for a single sport (if API key available)
    if api.api_key:
        print("\n2️⃣ Testing odds retrieval...")
        results = api.run_full_odds_update()
        print(f"   Update results: {results}")
    else:
        print("\n2️⃣ Skipping odds retrieval (no API key configured)")
        print("   To test with real data, add your API key to config/config.yaml")
    
    print("\n✅ BookmakerAPI test completed")

if __name__ == "__main__":
    main()
