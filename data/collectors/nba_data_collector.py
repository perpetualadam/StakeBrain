"""
NBA Data Collector for StakeBrain
Collects historical NBA data from shufinskiy/nba_data repository
"""

import requests
import json
import time
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from .base_collector import BaseDataCollector


class NBADataCollector(BaseDataCollector):
    """Collector for shufinskiy/nba_data historical NBA dataset"""
    
    def __init__(self, db_path: str = None):
        super().__init__('nba_data', db_path)
        self.sport_id = 4  # Basketball
        self.base_url = f"{self.repo_config.url}/main"
        
    def collect_data(self) -> Dict[str, Any]:
        """Collect NBA historical data from shufinskiy/nba_data repository"""
        try:
            self.logger.info("Starting NBA data collection from shufinskiy/nba_data")
            
            # Get list of available data files
            list_url = f"{self.base_url}/list_data.txt"
            response = requests.get(list_url, timeout=30)
            response.raise_for_status()
            
            # Parse the list file to get available datasets
            datasets = self._parse_data_list(response.text)
            
            # Focus on recent NBA stats data (last 3 seasons for initial implementation)
            target_seasons = ['2022', '2023', '2024']
            collected_data = []
            
            for season in target_seasons:
                season_data = self._collect_season_data(datasets, season)
                if season_data:
                    collected_data.extend(season_data)
                    
                # Rate limiting
                time.sleep(self.repo_config.rate_limit_delay)
            
            # Process and store the data
            records_inserted = self._process_nba_data(collected_data)

            self.logger.info(f"NBA data collection completed: {records_inserted} records inserted")

            return {
                'success': True,
                'records_collected': records_inserted,
                'data': [],  # Data already inserted into database
                'source': 'shufinskiy/nba_data',
                'attribution': self.repo_config.attribution
            }
            
        except Exception as e:
            self.logger.error(f"NBA data collection failed: {str(e)}")
            return {
                'success': False,
                'records_collected': 0,
                'data': [],
                'error': str(e),
                'source': 'shufinskiy/nba_data',
                'attribution': self.repo_config.attribution
            }
    
    def _parse_data_list(self, list_content: str) -> Dict[str, str]:
        """Parse the list_data.txt file to get dataset URLs"""
        datasets = {}
        for line in list_content.strip().split('\n'):
            if '=' in line:
                name, url = line.split('=', 1)
                datasets[name.strip()] = url.strip()
        return datasets
    
    def _collect_season_data(self, datasets: Dict[str, str], season: str) -> List[Dict]:
        """Collect data for a specific season"""
        season_data = []
        
        # Look for NBA stats data for the season
        dataset_key = f"nbastats_{season}"
        if dataset_key in datasets:
            try:
                self.logger.info(f"Downloading NBA stats for {season} season")
                
                # Download the compressed data file
                response = requests.get(datasets[dataset_key], timeout=60)
                response.raise_for_status()
                
                # For now, we'll simulate processing the data
                # In a full implementation, we would decompress and parse the CSV
                season_data.append({
                    'season': season,
                    'data_type': 'nbastats',
                    'file_size': len(response.content),
                    'downloaded_at': datetime.now().isoformat()
                })
                
                self.logger.info(f"Downloaded {len(response.content)} bytes for {season}")
                
            except Exception as e:
                self.logger.error(f"❌ Failed to download {season} data: {str(e)}")
        
        return season_data
    
    def _process_nba_data(self, raw_data: List[Dict]) -> int:
        """Process raw NBA data and insert into database"""
        records_inserted = 0

        db = self._get_database()

        # Ensure basketball sport exists
        self._ensure_basketball_sport(db)

        # Create NBA league
        nba_league_id = self._ensure_nba_league(db)

        # For demonstration, create sample fixtures from the collected data
        for data_item in raw_data:
            season = data_item['season']

            # Create and insert sample NBA fixtures for the season
            sample_fixtures = self._create_sample_fixtures(season, nba_league_id)
            records_inserted += self._insert_fixtures(db, sample_fixtures)

        return records_inserted
    
    def _ensure_basketball_sport(self, db) -> int:
        """Ensure basketball sport exists in database"""
        cursor = db.connection.cursor()

        # Check if basketball sport exists
        cursor.execute("SELECT id FROM sports WHERE name = 'basketball'")
        result = cursor.fetchone()

        if result:
            return result[0]

        # Create basketball sport with explicit ID
        cursor.execute("INSERT INTO sports (id, name) VALUES (4, 'basketball')")
        db.connection.commit()

        return 4
    
    def _ensure_nba_league(self, db) -> int:
        """Ensure NBA league exists in database"""
        cursor = db.connection.cursor()
        
        # Check if NBA league exists
        cursor.execute("SELECT id FROM leagues WHERE name = 'NBA' AND sport_id = 4")
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create NBA league
        cursor.execute("""
            INSERT INTO leagues (sport_id, name, country) 
            VALUES (4, 'NBA', 'USA')
        """)
        db.connection.commit()
        
        cursor.execute("SELECT id FROM leagues WHERE name = 'NBA' AND sport_id = 4")
        return cursor.fetchone()[0]
    
    def _create_sample_fixtures(self, season: str, league_id: int) -> List[Dict]:
        """Create sample NBA fixtures for demonstration"""
        fixtures = []
        
        # Sample NBA teams for demonstration
        teams = [
            "Los Angeles Lakers", "Boston Celtics", "Golden State Warriors",
            "Miami Heat", "Chicago Bulls", "New York Knicks"
        ]
        
        # Create a few sample fixtures
        for i in range(3):
            home_team = teams[i * 2]
            away_team = teams[i * 2 + 1]
            
            fixture_data = {
                'sport_id': 4,
                'league_id': league_id,
                'home_team_name': home_team,
                'away_team_name': away_team,
                'start_time': f"{season}-11-{15 + i:02d} 20:00:00",
                'status': 'completed',
                'home_score': 110 + i,
                'away_score': 105 + i,
                'result': 'home_win',
                'metadata': json.dumps({
                    'season': season,
                    'data_source': 'shufinskiy/nba_data',
                    'sample_data': True
                }),
                'data_hash': hashlib.sha256(f"{home_team}_{away_team}_{season}".encode()).hexdigest()[:16]
            }
            
            fixtures.append(fixture_data)
        
        return fixtures

    def _insert_fixtures(self, db, fixtures: List[Dict]) -> int:
        """Insert fixtures into database"""
        cursor = db.connection.cursor()
        records_inserted = 0

        for fixture in fixtures:
            try:
                # Check if fixture already exists (duplicate prevention)
                cursor.execute("""
                    SELECT id FROM fixtures
                    WHERE data_hash = ?
                """, (fixture['data_hash'],))

                if cursor.fetchone():
                    continue  # Skip duplicate

                # Insert fixture
                cursor.execute("""
                    INSERT INTO fixtures (
                        sport_id, league_id, home_team_id, away_team_id,
                        start_time, status, home_score, away_score, result,
                        metadata, data_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    fixture['sport_id'],
                    fixture['league_id'],
                    None,  # home_team_id (we're using names for now)
                    None,  # away_team_id (we're using names for now)
                    fixture['start_time'],
                    fixture['status'],
                    fixture['home_score'],
                    fixture['away_score'],
                    fixture['result'],
                    fixture['metadata'],
                    fixture['data_hash']
                ))

                records_inserted += 1

            except Exception as e:
                self.logger.error(f"Failed to insert fixture: {str(e)}")
                continue

        db.connection.commit()
        return records_inserted
    
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """Return the data schema for NBA data"""
        return {
            'fixtures': {
                'sport_id': int,
                'league_id': int,
                'home_team_name': str,
                'away_team_name': str,
                'start_time': str,
                'status': str,
                'home_score': int,
                'away_score': int,
                'result': str,
                'metadata': str,
                'data_hash': str
            },
            'teams': {
                'name': str,
                'sport_id': int,
                'league_id': int,
                'country': str,
                'data_hash': str
            },
            'leagues': {
                'sport_id': int,
                'name': str,
                'country': str
            }
        }
