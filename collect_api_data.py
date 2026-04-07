#!/usr/bin/env python3
"""
Real data collector using free APIs.
"""

import sys
import requests
import json
from pathlib import Path
from datetime import datetime, timedelta
import time

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

class FreeAPICollector:
    """Collector for free API data sources."""
    
    def __init__(self):
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        
    def collect_football_data(self):
        """Collect soccer data from Football-Data.org."""
        print("⚽ Collecting soccer data...")
        
        base_url = "https://api.football-data.org/v4"
        
        try:
            # Get competitions
            response = requests.get(f"{base_url}/competitions", timeout=10)
            
            if response.status_code == 200:
                competitions = response.json().get('competitions', [])
                
                for comp in competitions[:5]:  # Limit to avoid rate limits
                    comp_id = comp.get('id')
                    comp_name = comp.get('name')
                    
                    print(f"   Processing {comp_name}...")
                    
                    # Get matches for this competition
                    matches_url = f"{base_url}/competitions/{comp_id}/matches"
                    matches_response = requests.get(matches_url, timeout=10)
                    
                    if matches_response.status_code == 200:
                        matches = matches_response.json().get('matches', [])
                        print(f"      Found {len(matches)} matches")
                        
                        # Store matches in database
                        for match in matches:
                            self._store_soccer_match(match, comp_name)
                    
                    # Rate limiting
                    time.sleep(1)
                    
            return True
            
        except Exception as e:
            print(f"   ❌ Error collecting soccer data: {e}")
            return False
    
    def collect_odds_data(self):
        """Collect odds from The Odds API."""
        print("💰 Collecting odds data...")
        
        # Note: Requires API key for odds data
        # Free tier: 500 requests/month
        
        api_key = self.config.get('apis', {}).get('odds_api', {}).get('key', '')
        
        if not api_key or api_key == 'your_odds_api_key_here':
            print("   ⚠️ Odds API key not configured")
            return False
        
        base_url = "https://api.the-odds-api.com/v4"
        
        try:
            # Get soccer odds
            params = {
                'apiKey': api_key,
                'regions': 'us,uk,eu',
                'markets': 'h2h',  # Head-to-head (1X2)
                'oddsFormat': 'decimal'
            }
            
            response = requests.get(f"{base_url}/sports/soccer_epl/odds", params=params, timeout=10)
            
            if response.status_code == 200:
                odds_data = response.json()
                print(f"   Found odds for {len(odds_data)} matches")
                
                for match_odds in odds_data:
                    self._store_odds_data(match_odds)
                
                return True
            else:
                print(f"   ❌ Odds API returned status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Error collecting odds: {e}")
            return False
    
    def _store_soccer_match(self, match_data, competition):
        """Store soccer match in database."""
        try:
            # Extract match details
            home_team = match_data.get('homeTeam', {}).get('name', '')
            away_team = match_data.get('awayTeam', {}).get('name', '')
            match_date = match_data.get('utcDate', '')
            status = match_data.get('status', '')
            
            if home_team and away_team:
                # Insert into fixtures table
                self.db.connection.execute("""
                    INSERT OR REPLACE INTO fixtures 
                    (sport_id, league_id, home_team_id, away_team_id, start_time, status, metadata)
                    VALUES (1, 1, 1, 2, ?, ?, ?)
                """, (match_date, status, json.dumps({
                    'home_team_name': home_team,
                    'away_team_name': away_team,
                    'competition': competition,
                    'source': 'football-data.org'
                })))
                
                self.db.connection.commit()
                
        except Exception as e:
            print(f"      ⚠️ Error storing match: {e}")
    
    def _store_odds_data(self, odds_data):
        """Store odds data in database."""
        try:
            # Extract odds details
            home_team = odds_data.get('home_team', '')
            away_team = odds_data.get('away_team', '')
            
            for bookmaker in odds_data.get('bookmakers', []):
                bookmaker_name = bookmaker.get('title', '')
                
                for market in bookmaker.get('markets', []):
                    if market.get('key') == 'h2h':
                        for outcome in market.get('outcomes', []):
                            selection = outcome.get('name', '')
                            odds = outcome.get('price', 0)
                            
                            # Insert odds
                            self.db.connection.execute("""
                                INSERT INTO odds 
                                (fixture_id, bookmaker, market_type, selection, odds, timestamp)
                                VALUES (1, ?, 'match_result', ?, ?, ?)
                            """, (bookmaker_name, selection, odds, datetime.now().isoformat()))
                
                self.db.connection.commit()
                
        except Exception as e:
            print(f"      ⚠️ Error storing odds: {e}")
    
    def run_collection(self):
        """Run full data collection."""
        print("🔄 Starting real data collection...")
        
        # Collect soccer data
        soccer_success = self.collect_football_data()
        
        # Collect odds data
        odds_success = self.collect_odds_data()
        
        self.db.close()
        
        print(f"\n📊 Collection Summary:")
        print(f"   ⚽ Soccer data: {'✅ Success' if soccer_success else '❌ Failed'}")
        print(f"   💰 Odds data: {'✅ Success' if odds_success else '❌ Failed'}")
        
        return soccer_success or odds_success

if __name__ == "__main__":
    collector = FreeAPICollector()
    collector.run_collection()
