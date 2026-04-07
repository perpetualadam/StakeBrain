#!/usr/bin/env python3
"""
Setup real soccer data for StakeBrain.
Multiple approaches: API registration, CSV downloads, and free sources.
"""

import sys
import requests
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta
import time

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config, update_config
from data.database import StakeBrainDB

class SoccerDataSetup:
    """Setup soccer data from multiple sources."""
    
    def __init__(self):
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.soccer_dir = Path("data/historical/soccer")
        self.soccer_dir.mkdir(parents=True, exist_ok=True)
        
    def test_football_data_api_with_key(self):
        """Test Football-Data.org API with user's API key."""
        print("⚽ Testing Football-Data.org API...")
        
        api_key = self.config.get('apis', {}).get('football_data', {}).get('api_key', '')
        
        if not api_key or api_key == 'your_football_data_api_key_here':
            print("   ⚠️ No API key configured")
            print("   📋 To get free API key:")
            print("      1. Visit: https://www.football-data.org/client/register")
            print("      2. Register for free account (10 requests/minute)")
            print("      3. Add API key to config/config.yaml")
            return False
        
        try:
            headers = {'X-Auth-Token': api_key}
            response = requests.get(
                "https://api.football-data.org/v4/competitions", 
                headers=headers, 
                timeout=10
            )
            
            if response.status_code == 200:
                competitions = response.json().get('competitions', [])
                print(f"   ✅ API working! Found {len(competitions)} competitions")
                
                # Show major leagues
                major_leagues = [comp for comp in competitions 
                               if comp.get('code') in ['PL', 'PD', 'BL1', 'SA', 'FL1']]
                
                for league in major_leagues:
                    print(f"      - {league.get('name')} ({league.get('code')})")
                
                return True
            else:
                print(f"   ❌ API error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ API test failed: {e}")
            return False
    
    def download_free_soccer_datasets(self):
        """Download free soccer datasets from GitHub and other sources."""
        print("\n📥 Downloading Free Soccer Datasets...")
        
        # Free soccer datasets
        datasets = [
            {
                'name': 'English Premier League 2023-24',
                'url': 'https://www.football-data.co.uk/mmz4281/2324/E0.csv',
                'file': 'epl_2023_24.csv',
                'league': 'Premier League'
            },
            {
                'name': 'English Premier League 2022-23',
                'url': 'https://www.football-data.co.uk/mmz4281/2223/E0.csv',
                'file': 'epl_2022_23.csv',
                'league': 'Premier League'
            },
            {
                'name': 'Spanish La Liga 2023-24',
                'url': 'https://www.football-data.co.uk/mmz4281/2324/SP1.csv',
                'file': 'laliga_2023_24.csv',
                'league': 'La Liga'
            },
            {
                'name': 'German Bundesliga 2023-24',
                'url': 'https://www.football-data.co.uk/mmz4281/2324/D1.csv',
                'file': 'bundesliga_2023_24.csv',
                'league': 'Bundesliga'
            },
            {
                'name': 'Italian Serie A 2023-24',
                'url': 'https://www.football-data.co.uk/mmz4281/2324/I1.csv',
                'file': 'seriea_2023_24.csv',
                'league': 'Serie A'
            },
            {
                'name': 'French Ligue 1 2023-24',
                'url': 'https://www.football-data.co.uk/mmz4281/2324/F1.csv',
                'file': 'ligue1_2023_24.csv',
                'league': 'Ligue 1'
            }
        ]
        
        downloaded = 0
        
        for dataset in datasets:
            try:
                print(f"   📥 Downloading {dataset['name']}...")
                
                response = requests.get(dataset['url'], timeout=30)
                
                if response.status_code == 200:
                    file_path = self.soccer_dir / dataset['file']
                    
                    # Save CSV file
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(response.text)
                    
                    # Count matches
                    with open(file_path, 'r', encoding='utf-8') as f:
                        reader = csv.reader(f)
                        rows = list(reader)
                        match_count = len(rows) - 1  # Exclude header
                    
                    print(f"      ✅ Downloaded {match_count} matches")
                    downloaded += 1
                    
                    # Process immediately
                    self._process_football_data_csv(file_path, dataset['league'])
                    
                else:
                    print(f"      ❌ Failed: {response.status_code}")
                
                time.sleep(1)  # Be respectful
                
            except Exception as e:
                print(f"      ❌ Error downloading {dataset['name']}: {e}")
        
        print(f"   📊 Downloaded {downloaded}/{len(datasets)} datasets")
        return downloaded > 0
    
    def _process_football_data_csv(self, file_path, league_name):
        """Process football-data.co.uk CSV format."""
        try:
            # Ensure soccer sport exists
            self._ensure_sport_exists('soccer')
            sport_id = self._get_sport_id('soccer')
            league_id = self._ensure_league_exists(league_name, sport_id)
            
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    # Extract match data
                    date_str = row.get('Date', '')
                    home_team = row.get('HomeTeam', '')
                    away_team = row.get('AwayTeam', '')
                    home_score = row.get('FTHG', '')  # Full Time Home Goals
                    away_score = row.get('FTAG', '')  # Full Time Away Goals
                    
                    if not home_team or not away_team:
                        continue
                    
                    # Convert date format (DD/MM/YY to YYYY-MM-DD)
                    try:
                        if date_str:
                            date_parts = date_str.split('/')
                            if len(date_parts) == 3:
                                day, month, year = date_parts
                                # Handle 2-digit year
                                if len(year) == 2:
                                    year = '20' + year if int(year) < 50 else '19' + year
                                match_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                            else:
                                match_date = datetime.now().isoformat()
                        else:
                            match_date = datetime.now().isoformat()
                    except:
                        match_date = datetime.now().isoformat()
                    
                    # Ensure teams exist
                    home_team_id = self._ensure_team_exists(home_team, sport_id)
                    away_team_id = self._ensure_team_exists(away_team, sport_id)
                    
                    # Insert fixture
                    self.db.connection.execute("""
                        INSERT OR REPLACE INTO fixtures 
                        (sport_id, league_id, home_team_id, away_team_id, start_time, status, metadata)
                        VALUES (?, ?, ?, ?, ?, 'FINISHED', ?)
                    """, (sport_id, league_id, home_team_id, away_team_id, match_date, json.dumps({
                        'league': league_name,
                        'home_score': home_score,
                        'away_score': away_score,
                        'source': 'football-data.co.uk',
                        'home_team_name': home_team,
                        'away_team_name': away_team,
                        # Include betting odds if available
                        'b365_home': row.get('B365H', ''),
                        'b365_draw': row.get('B365D', ''),
                        'b365_away': row.get('B365A', ''),
                    })))
            
            self.db.connection.commit()
            
        except Exception as e:
            print(f"      ⚠️ Error processing {file_path}: {e}")
    
    def collect_with_api_key(self):
        """Collect data using Football-Data.org API."""
        print("\n🔑 Collecting with API Key...")
        
        api_key = self.config.get('apis', {}).get('football_data', {}).get('api_key', '')
        
        if not api_key or api_key == 'your_football_data_api_key_here':
            print("   ⚠️ API key not configured")
            return False
        
        headers = {'X-Auth-Token': api_key}
        base_url = "https://api.football-data.org/v4"
        
        # Major competition codes
        competitions = ['PL', 'PD', 'BL1', 'SA', 'FL1', 'CL']
        matches_collected = 0
        
        for comp_code in competitions:
            try:
                print(f"   📊 Processing {comp_code}...")
                
                # Get competition details
                comp_response = requests.get(
                    f"{base_url}/competitions/{comp_code}", 
                    headers=headers, 
                    timeout=15
                )
                
                if comp_response.status_code != 200:
                    print(f"      ❌ Competition not found: {comp_code}")
                    continue
                
                comp_data = comp_response.json()
                comp_name = comp_data.get('name', comp_code)
                
                # Get matches for current and previous season
                for season_offset in [0, 1]:
                    current_year = datetime.now().year
                    season_year = current_year - season_offset
                    
                    matches_response = requests.get(
                        f"{base_url}/competitions/{comp_code}/matches",
                        headers=headers,
                        params={'season': season_year},
                        timeout=15
                    )
                    
                    if matches_response.status_code == 200:
                        matches_data = matches_response.json()
                        matches = matches_data.get('matches', [])
                        
                        print(f"      {season_year}: {len(matches)} matches")
                        
                        for match in matches:
                            if self._store_api_match(match, comp_name, comp_code):
                                matches_collected += 1
                    
                    time.sleep(6)  # Rate limiting: 10 requests per minute
                
            except Exception as e:
                print(f"      ⚠️ Error processing {comp_code}: {e}")
        
        print(f"   ✅ Collected {matches_collected} matches via API")
        return matches_collected > 0
    
    def _store_api_match(self, match_data, competition, comp_code):
        """Store match from API data."""
        try:
            home_team_data = match_data.get('homeTeam', {})
            away_team_data = match_data.get('awayTeam', {})
            
            home_team = home_team_data.get('name', '')
            away_team = away_team_data.get('name', '')
            match_date = match_data.get('utcDate', '')
            status = match_data.get('status', '')
            
            if not home_team or not away_team:
                return False
            
            # Get score if available
            score = match_data.get('score', {})
            full_time = score.get('fullTime', {})
            home_score = full_time.get('home')
            away_score = full_time.get('away')
            
            # Ensure database entities exist
            sport_id = self._get_sport_id('soccer')
            league_id = self._ensure_league_exists(competition, sport_id)
            home_team_id = self._ensure_team_exists(home_team, sport_id)
            away_team_id = self._ensure_team_exists(away_team, sport_id)
            
            # Insert fixture
            self.db.connection.execute("""
                INSERT OR REPLACE INTO fixtures 
                (sport_id, league_id, home_team_id, away_team_id, start_time, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (sport_id, league_id, home_team_id, away_team_id, match_date, status, json.dumps({
                'competition': competition,
                'comp_code': comp_code,
                'home_score': home_score,
                'away_score': away_score,
                'source': 'football-data.org-api',
                'match_id': match_data.get('id'),
                'home_team_name': home_team,
                'away_team_name': away_team
            })))
            
            self.db.connection.commit()
            return True
            
        except Exception as e:
            print(f"      ⚠️ Error storing match: {e}")
            return False
    
    def _ensure_sport_exists(self, sport_name):
        """Ensure sport exists in database."""
        self.db.connection.execute("""
            INSERT OR IGNORE INTO sports (name) VALUES (?)
        """, (sport_name,))
        self.db.connection.commit()
    
    def _ensure_league_exists(self, league_name, sport_id):
        """Ensure league exists and return ID."""
        cursor = self.db.connection.execute("""
            SELECT id FROM leagues WHERE name = ? AND sport_id = ?
        """, (league_name, sport_id))
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        cursor = self.db.connection.execute("""
            INSERT INTO leagues (sport_id, name, country) VALUES (?, ?, ?)
        """, (sport_id, league_name, 'International'))
        self.db.connection.commit()
        return cursor.lastrowid
    
    def _ensure_team_exists(self, team_name, sport_id):
        """Ensure team exists and return ID."""
        cursor = self.db.connection.execute("""
            SELECT id FROM teams WHERE name = ? AND sport_id = ?
        """, (team_name, sport_id))
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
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
    
    def verify_soccer_data(self):
        """Verify collected soccer data."""
        print("\n🔍 Verifying Soccer Data...")
        
        # Check fixtures
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer'
        """)
        soccer_fixtures = cursor.fetchone()[0]
        
        # Check teams
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM teams t
            JOIN sports s ON t.sport_id = s.id
            WHERE s.name = 'soccer'
        """)
        soccer_teams = cursor.fetchone()[0]
        
        # Check leagues
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM leagues l
            JOIN sports s ON l.sport_id = s.id
            WHERE s.name = 'soccer'
        """)
        soccer_leagues = cursor.fetchone()[0]
        
        # Sample teams
        cursor = self.db.connection.execute("""
            SELECT t.name FROM teams t
            JOIN sports s ON t.sport_id = s.id
            WHERE s.name = 'soccer'
            LIMIT 5
        """)
        sample_teams = [row[0] for row in cursor.fetchall()]
        
        print(f"   ⚽ Soccer fixtures: {soccer_fixtures}")
        print(f"   🏟️ Soccer teams: {soccer_teams}")
        print(f"   🏆 Soccer leagues: {soccer_leagues}")
        print(f"   👥 Sample teams: {', '.join(sample_teams)}")
        
        return {
            'fixtures': soccer_fixtures,
            'teams': soccer_teams,
            'leagues': soccer_leagues,
            'sample_teams': sample_teams
        }
    
    def run_setup(self):
        """Run complete soccer data setup."""
        print("⚽ Soccer Data Setup")
        print("=" * 40)
        
        # Test API
        api_works = self.test_football_data_api_with_key()
        
        # Download free datasets
        csv_success = self.download_free_soccer_datasets()
        
        # Try API collection if key is available
        api_success = False
        if api_works:
            api_success = self.collect_with_api_key()
        
        # Verify data
        stats = self.verify_soccer_data()
        
        self.db.close()
        
        print("\n" + "=" * 40)
        print("📊 SOCCER DATA SETUP SUMMARY")
        print("=" * 40)
        
        print(f"🔑 API Access: {'✅ Working' if api_works else '❌ Need key'}")
        print(f"📥 CSV Downloads: {'✅ Success' if csv_success else '❌ Failed'}")
        print(f"🌐 API Collection: {'✅ Success' if api_success else '⚠️ Skipped'}")
        print(f"⚽ Total Fixtures: {stats['fixtures']}")
        print(f"🏟️ Total Teams: {stats['teams']}")
        print(f"🏆 Total Leagues: {stats['leagues']}")
        
        if stats['fixtures'] > 0:
            print("\n🎉 SUCCESS: Real soccer data collected!")
            print("\n📋 Next Steps:")
            print("1. Generate soccer predictions using Dixon-Coles model")
            print("2. Create sample odds for soccer matches")
            print("3. Train models on historical soccer data")
            print("4. Add soccer opportunities to dashboard")
        else:
            print("\n⚠️ LIMITED SUCCESS: Consider getting API key")
            print("\n📋 To improve data collection:")
            print("1. Register at: https://www.football-data.org/client/register")
            print("2. Add API key to config/config.yaml")
            print("3. Re-run this script")
        
        return stats['fixtures'] > 0

if __name__ == "__main__":
    setup = SoccerDataSetup()
    setup.run_setup()
