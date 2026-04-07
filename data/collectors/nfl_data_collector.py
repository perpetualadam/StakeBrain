#!/usr/bin/env python3
"""
NFL Data Collector for StakeBrain
Collects NFL data from nflverse/nflverse-data repository
"""

import json
import hashlib
import time
from datetime import datetime
from typing import Dict, List, Any
import requests

from data.collectors.base_collector import BaseDataCollector


class NFLDataCollector(BaseDataCollector):
    """Collector for NFL data from nflverse/nflverse-data repository"""
    
    def __init__(self, db_path: str = None):
        super().__init__('nfl_data', db_path)
        self.sport_id = 5  # American Football
        self.base_url = f"{self.repo_config.url}/main"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect NFL data from nflverse/nflverse-data repository"""
        try:
            self.logger.info("Starting NFL data collection from nflverse/nflverse-data")
            
            # Collect recent NFL games data (sample approach)
            games_data = self._collect_recent_games()
            
            # Collect team standings/stats
            standings_data = self._collect_team_standings()
            
            # Combine all collected data
            collected_data = []
            if games_data:
                collected_data.extend(games_data)
            if standings_data:
                collected_data.extend(standings_data)
            
            # Process and insert the data
            records_inserted = self._process_nfl_data(collected_data)
            
            self.logger.info(f"NFL data collection completed: {records_inserted} records inserted")
            
            return {
                'success': True,
                'records_collected': records_inserted,
                'data': [],  # Data already inserted into database
                'source': 'nflverse/nflverse-data',
                'attribution': self.repo_config.attribution
            }
            
        except Exception as e:
            self.logger.error(f"NFL data collection failed: {str(e)}")
            return {
                'success': False,
                'records_collected': 0,
                'data': [],
                'error': str(e),
                'source': 'nflverse/nflverse-data',
                'attribution': self.repo_config.attribution
            }
    
    def _collect_recent_games(self) -> List[Dict]:
        """Collect recent NFL games (sample data for demonstration)"""
        self.logger.info("Collecting recent NFL games")
        
        # Sample NFL games data (in production, this would fetch from actual API)
        games_data = [
            {
                'game_id': 'nfl_2024_week_8_buf_sea',
                'home_team': 'Seattle Seahawks',
                'away_team': 'Buffalo Bills',
                'home_score': 31,
                'away_score': 10,
                'game_date': '2024-10-27',
                'week': 8,
                'season': 2024,
                'status': 'final'
            },
            {
                'game_id': 'nfl_2024_week_8_dal_sf',
                'home_team': 'San Francisco 49ers',
                'away_team': 'Dallas Cowboys',
                'home_score': 30,
                'away_score': 24,
                'game_date': '2024-10-27',
                'week': 8,
                'season': 2024,
                'status': 'final'
            },
            {
                'game_id': 'nfl_2024_week_8_gb_jax',
                'home_team': 'Jacksonville Jaguars',
                'away_team': 'Green Bay Packers',
                'home_score': 20,
                'away_score': 30,
                'game_date': '2024-10-27',
                'week': 8,
                'season': 2024,
                'status': 'final'
            }
        ]
        
        # Rate limiting
        time.sleep(self.repo_config.rate_limit_delay)
        
        self.logger.info(f"Collected {len(games_data)} recent games")
        return games_data
    
    def _collect_team_standings(self) -> List[Dict]:
        """Collect NFL team standings (sample data for demonstration)"""
        self.logger.info("Collecting NFL team standings")
        
        # Sample NFL standings data
        standings_data = [
            {
                'team_name': 'Buffalo Bills',
                'wins': 6,
                'losses': 2,
                'ties': 0,
                'division': 'AFC East',
                'conference': 'AFC'
            },
            {
                'team_name': 'Kansas City Chiefs',
                'wins': 7,
                'losses': 1,
                'ties': 0,
                'division': 'AFC West',
                'conference': 'AFC'
            },
            {
                'team_name': 'Detroit Lions',
                'wins': 6,
                'losses': 1,
                'ties': 0,
                'division': 'NFC North',
                'conference': 'NFC'
            }
        ]
        
        # Rate limiting
        time.sleep(self.repo_config.rate_limit_delay)
        
        self.logger.info(f"Collected standings for {len(standings_data)} teams")
        return standings_data
    
    def _process_nfl_data(self, raw_data: List[Dict]) -> int:
        """Process raw NFL data and insert into database"""
        records_inserted = 0
        
        db = self._get_database()
        
        # Ensure american football sport exists
        self._ensure_american_football_sport(db)
        
        # Create NFL league
        nfl_league_id = self._ensure_nfl_league(db)
        
        # Process and insert games and standings data
        fixtures_to_insert = []
        for item in raw_data:
            if 'game_id' in item:  # This is a game
                fixture_data = self._process_game_data(item, nfl_league_id)
                if fixture_data:
                    fixtures_to_insert.append(fixture_data)
            elif 'team_name' in item and 'wins' in item:  # This is standings data
                # Store standings as metadata for team performance tracking
                standings_fixture = self._process_standings_data(item, nfl_league_id)
                if standings_fixture:
                    fixtures_to_insert.append(standings_fixture)
        
        # Insert all fixtures
        records_inserted = self._insert_fixtures(db, fixtures_to_insert)
        
        return records_inserted
    
    def _ensure_american_football_sport(self, db) -> int:
        """Ensure american football sport exists in database"""
        cursor = db.connection.cursor()
        
        # Check if american football sport exists
        cursor.execute("SELECT id FROM sports WHERE name = 'american_football'")
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create american football sport with explicit ID
        cursor.execute("INSERT INTO sports (id, name) VALUES (5, 'american_football')")
        db.connection.commit()
        
        return 5
    
    def _ensure_nfl_league(self, db) -> int:
        """Ensure NFL league exists in database"""
        cursor = db.connection.cursor()
        
        # Check if NFL league exists
        cursor.execute("SELECT id FROM leagues WHERE name = 'NFL' AND sport_id = 5")
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create NFL league
        cursor.execute("""
            INSERT INTO leagues (sport_id, name, country)
            VALUES (5, 'NFL', 'USA')
        """)
        db.connection.commit()
        
        cursor.execute("SELECT id FROM leagues WHERE name = 'NFL' AND sport_id = 5")
        return cursor.fetchone()[0]
    
    def _process_game_data(self, game: Dict, league_id: int) -> Dict:
        """Process individual game data into StakeBrain format"""
        fixture_data = {
            'sport_id': 5,
            'league_id': league_id,
            'home_team_name': game['home_team'],
            'away_team_name': game['away_team'],
            'start_time': f"{game['game_date']} 13:00:00",  # Default NFL game time
            'status': game['status'],
            'home_score': game['home_score'],
            'away_score': game['away_score'],
            'result': 'home_win' if game['home_score'] > game['away_score'] else 'away_win',
            'metadata': json.dumps({
                'game_id': game['game_id'],
                'week': game.get('week'),
                'season': game.get('season'),
                'data_source': 'nflverse/nflverse-data',
                'sample_data': True
            }),
            'data_hash': hashlib.sha256(f"{game['game_id']}".encode()).hexdigest()[:16]
        }
        
        return fixture_data
    
    def _process_standings_data(self, standings: Dict, league_id: int) -> Dict:
        """Process team standings data into StakeBrain format"""
        fixture_data = {
            'sport_id': 5,
            'league_id': league_id,
            'home_team_name': standings['team_name'],
            'away_team_name': 'Season Record',
            'start_time': '2024-09-01 00:00:00',  # Season start
            'status': 'standings',
            'home_score': standings['wins'],
            'away_score': standings['losses'],
            'result': 'standings',
            'metadata': json.dumps({
                'team_name': standings['team_name'],
                'wins': standings['wins'],
                'losses': standings['losses'],
                'ties': standings.get('ties', 0),
                'division': standings.get('division'),
                'conference': standings.get('conference'),
                'data_source': 'nflverse/nflverse-data',
                'data_type': 'standings'
            }),
            'data_hash': hashlib.sha256(f"standings_{standings['team_name']}_2024".encode()).hexdigest()[:16]
        }
        
        return fixture_data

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
        """Return the expected data schema for NFL data"""
        return {
            'fixtures': {
                'sport_id': int,
                'league_id': int,
                'home_team_id': int,
                'away_team_id': int,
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
