#!/usr/bin/env python3
"""
Collect historical sports data from free sources.
This script gathers real historical data for model training.
"""

import sys
import requests
import json
from pathlib import Path
from datetime import datetime, timedelta
import time
import csv

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

class HistoricalDataCollector:
    """Collector for historical sports data."""
    
    def __init__(self):
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.session = requests.Session()
        
        # Setup session headers
        self.session.headers.update({
            'User-Agent': 'StakeBrain/1.0 (Educational Research)'
        })
        
    def collect_soccer_historical(self, seasons=2):
        """Collect historical soccer data from Football-Data.org."""
        print(f"⚽ Collecting {seasons} seasons of soccer data...")
        
        base_url = "https://api.football-data.org/v4"
        
        try:
            # Get major competitions
            competitions_response = self.session.get(f"{base_url}/competitions", timeout=15)
            
            if competitions_response.status_code != 200:
                print(f"   ❌ Failed to get competitions: {competitions_response.status_code}")
                return False
            
            competitions = competitions_response.json().get('competitions', [])
            
            # Focus on major leagues for quality data
            major_leagues = [
                'PL',   # Premier League
                'PD',   # La Liga
                'BL1',  # Bundesliga
                'SA',   # Serie A
                'FL1',  # Ligue 1
                'CL',   # Champions League
            ]
            
            matches_collected = 0
            
            for comp in competitions:
                comp_code = comp.get('code', '')
                comp_name = comp.get('name', '')
                comp_id = comp.get('id')
                
                if comp_code in major_leagues:
                    print(f"   📊 Processing {comp_name} ({comp_code})...")
                    
                    # Get matches for this competition
                    matches_url = f"{base_url}/competitions/{comp_id}/matches"
                    
                    # Get current season and previous seasons
                    for season_offset in range(seasons):
                        try:
                            current_year = datetime.now().year
                            season_year = current_year - season_offset
                            
                            params = {
                                'season': season_year
                            }
                            
                            matches_response = self.session.get(matches_url, params=params, timeout=15)
                            
                            if matches_response.status_code == 200:
                                matches_data = matches_response.json()
                                matches = matches_data.get('matches', [])
                                
                                print(f"      {season_year}: {len(matches)} matches")
                                
                                for match in matches:
                                    if self._store_soccer_match(match, comp_name, comp_code):
                                        matches_collected += 1
                                
                            elif matches_response.status_code == 404:
                                print(f"      {season_year}: No data available")
                            else:
                                print(f"      {season_year}: Error {matches_response.status_code}")
                            
                            # Rate limiting - be respectful
                            time.sleep(2)
                            
                        except Exception as e:
                            print(f"      ⚠️ Error getting {season_year} data: {e}")
                            continue
                    
                    # Longer pause between competitions
                    time.sleep(5)
            
            print(f"   ✅ Collected {matches_collected} historical matches")
            return matches_collected > 0
            
        except Exception as e:
            print(f"   ❌ Error collecting soccer data: {e}")
            return False
    
    def _store_soccer_match(self, match_data, competition, comp_code):
        """Store soccer match in database."""
        try:
            # Extract match details
            home_team_data = match_data.get('homeTeam', {})
            away_team_data = match_data.get('awayTeam', {})
            
            home_team = home_team_data.get('name', '')
            away_team = away_team_data.get('name', '')
            match_date = match_data.get('utcDate', '')
            status = match_data.get('status', '')
            
            # Get score if match is finished
            score = match_data.get('score', {})
            full_time = score.get('fullTime', {})
            home_score = full_time.get('home')
            away_score = full_time.get('away')
            
            if not home_team or not away_team:
                return False
            
            # Ensure we have sports and teams in database
            self._ensure_sport_exists('soccer')
            self._ensure_league_exists(competition, comp_code, 'soccer')
            home_team_id = self._ensure_team_exists(home_team, 'soccer')
            away_team_id = self._ensure_team_exists(away_team, 'soccer')
            
            # Get sport and league IDs
            sport_id = self._get_sport_id('soccer')
            league_id = self._get_league_id(comp_code)
            
            # Insert fixture
            cursor = self.db.connection.execute("""
                INSERT OR REPLACE INTO fixtures 
                (sport_id, league_id, home_team_id, away_team_id, start_time, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (sport_id, league_id, home_team_id, away_team_id, match_date, status, json.dumps({
                'competition': competition,
                'comp_code': comp_code,
                'home_score': home_score,
                'away_score': away_score,
                'source': 'football-data.org',
                'match_id': match_data.get('id')
            })))
            
            self.db.connection.commit()
            return True
            
        except Exception as e:
            print(f"      ⚠️ Error storing match {home_team} vs {away_team}: {e}")
            return False
    
    def _ensure_sport_exists(self, sport_name):
        """Ensure sport exists in database."""
        self.db.connection.execute("""
            INSERT OR IGNORE INTO sports (name) VALUES (?)
        """, (sport_name,))
        self.db.connection.commit()
    
    def _ensure_league_exists(self, league_name, league_code, sport_name):
        """Ensure league exists in database."""
        sport_id = self._get_sport_id(sport_name)
        self.db.connection.execute("""
            INSERT OR IGNORE INTO leagues (sport_id, name, country) VALUES (?, ?, ?)
        """, (sport_id, league_name, league_code))
        self.db.connection.commit()
    
    def _ensure_team_exists(self, team_name, sport_name):
        """Ensure team exists in database and return ID."""
        sport_id = self._get_sport_id(sport_name)
        
        # Try to get existing team
        cursor = self.db.connection.execute("""
            SELECT id FROM teams WHERE name = ? AND sport_id = ?
        """, (team_name, sport_id))
        
        result = cursor.fetchone()
        if result:
            return result[0]
        
        # Insert new team
        cursor = self.db.connection.execute("""
            INSERT INTO teams (name, sport_id) VALUES (?, ?)
        """, (team_name, sport_id))
        self.db.connection.commit()
        return cursor.lastrowid
    
    def _get_sport_id(self, sport_name):
        """Get sport ID."""
        cursor = self.db.connection.execute("""
            SELECT id FROM sports WHERE name = ?
        """, (sport_name,))
        result = cursor.fetchone()
        return result[0] if result else None
    
    def _get_league_id(self, league_code):
        """Get league ID by code."""
        cursor = self.db.connection.execute("""
            SELECT id FROM leagues WHERE country = ?
        """, (league_code,))
        result = cursor.fetchone()
        return result[0] if result else None
    
    def download_tennis_historical(self):
        """Download tennis historical data from free sources."""
        print("🎾 Collecting tennis historical data...")
        
        # Create tennis data directory
        tennis_dir = Path("data/historical/tennis")
        tennis_dir.mkdir(parents=True, exist_ok=True)
        
        # ATP data sources (free historical data)
        atp_sources = [
            {
                'name': 'ATP Matches 2023',
                'url': 'https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master/atp_matches_2023.csv',
                'file': 'atp_matches_2023.csv'
            },
            {
                'name': 'ATP Matches 2022',
                'url': 'https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master/atp_matches_2022.csv',
                'file': 'atp_matches_2022.csv'
            },
            {
                'name': 'ATP Rankings',
                'url': 'https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master/atp_rankings_current.csv',
                'file': 'atp_rankings_current.csv'
            }
        ]
        
        downloaded = 0
        
        for source in atp_sources:
            try:
                print(f"   📥 Downloading {source['name']}...")
                
                response = self.session.get(source['url'], timeout=30)
                
                if response.status_code == 200:
                    file_path = tennis_dir / source['file']
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(response.text)
                    
                    # Count rows
                    with open(file_path, 'r', encoding='utf-8') as f:
                        reader = csv.reader(f)
                        row_count = sum(1 for row in reader) - 1  # Exclude header
                    
                    print(f"      ✅ Downloaded {row_count} records")
                    downloaded += 1
                else:
                    print(f"      ❌ Failed: {response.status_code}")
                
                time.sleep(1)  # Be respectful
                
            except Exception as e:
                print(f"      ❌ Error downloading {source['name']}: {e}")
        
        print(f"   📊 Downloaded {downloaded}/{len(atp_sources)} tennis datasets")
        return downloaded > 0
    
    def create_greyhound_data_placeholder(self):
        """Create placeholder for greyhound data (limited free sources)."""
        print("🐕 Setting up greyhound data collection...")
        
        greyhound_dir = Path("data/historical/greyhound")
        greyhound_dir.mkdir(parents=True, exist_ok=True)
        
        # Create instructions for manual data collection
        instructions = """
# Greyhound Racing Historical Data

## Free Sources (Manual Collection Required):

1. **Racing Post** (UK): https://www.racingpost.com/greyhound
   - Historical race results
   - Dog form data
   - Track information

2. **Greyhound-Data.com**: http://greyhound-data.com
   - Pedigree information
   - Historical performance

3. **Track Websites**:
   - Individual track websites often have historical data
   - Export race results manually

## Data Format Needed:
- Race date and track
- Dog names and trap numbers
- Finishing positions
- Race times
- Track conditions

## Collection Process:
1. Visit track websites
2. Download race results (usually CSV format)
3. Place files in this directory
4. Run greyhound data processor

Note: Greyhound racing has limited free APIs.
Consider focusing on soccer and tennis initially.
"""
        
        with open(greyhound_dir / "README.md", "w") as f:
            f.write(instructions)
        
        print("   📋 Created greyhound data collection guide")
        print("   ⚠️ Manual collection required - see data/historical/greyhound/README.md")
        return True
    
    def run_collection(self):
        """Run full historical data collection."""
        print("📚 StakeBrain Historical Data Collection")
        print("=" * 50)
        
        # Collect soccer data
        soccer_success = self.collect_soccer_historical(seasons=2)
        
        # Download tennis data
        tennis_success = self.download_tennis_historical()
        
        # Setup greyhound data collection
        greyhound_setup = self.create_greyhound_data_placeholder()
        
        self.db.close()
        
        print("\n" + "=" * 50)
        print("📊 HISTORICAL DATA COLLECTION SUMMARY")
        print("=" * 50)
        
        print(f"⚽ Soccer Data: {'✅ Collected' if soccer_success else '❌ Failed'}")
        print(f"🎾 Tennis Data: {'✅ Downloaded' if tennis_success else '❌ Failed'}")
        print(f"🐕 Greyhound Setup: {'✅ Ready' if greyhound_setup else '❌ Failed'}")
        
        if soccer_success or tennis_success:
            print("\n🎉 SUCCESS: Real historical data collected!")
            print("\n📋 Next Steps:")
            print("1. Verify data in production database")
            print("2. Train models on historical data")
            print("3. Run backtests to validate models")
            print("4. Switch dashboard to production database")
        else:
            print("\n❌ COLLECTION FAILED")
            print("Check internet connection and try again")
        
        return soccer_success or tennis_success

if __name__ == "__main__":
    collector = HistoricalDataCollector()
    collector.run_collection()
