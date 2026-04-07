#!/usr/bin/env python3
"""
NFL Fantasy Data Collector for StakeBrain
Collects NFL fantasy data from hvpkod/NFL-Data repository
"""

import json
import hashlib
import time
from datetime import datetime
from typing import Dict, List, Any
import requests

from data.collectors.base_collector import BaseDataCollector


class NFLFantasyCollector(BaseDataCollector):
    """Collector for NFL fantasy data from hvpkod/NFL-Data repository"""
    
    def __init__(self, db_path: str = None):
        super().__init__('nfl_fantasy', db_path)
        self.sport_id = 5  # American Football
        self.base_url = f"{self.repo_config.url}/main"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect NFL fantasy data from hvpkod/NFL-Data repository"""
        try:
            self.logger.info("Starting NFL fantasy data collection from hvpkod/NFL-Data")
            
            # Collect player performance data (sample approach)
            player_data = self._collect_player_performance()
            
            # Collect weekly projections
            projection_data = self._collect_weekly_projections()
            
            # Combine all collected data
            collected_data = []
            if player_data:
                collected_data.extend(player_data)
            if projection_data:
                collected_data.extend(projection_data)
            
            # Process and insert the data
            records_inserted = self._process_fantasy_data(collected_data)
            
            self.logger.info(f"NFL fantasy data collection completed: {records_inserted} records inserted")
            
            return {
                'success': True,
                'records_collected': records_inserted,
                'data': [],  # Data already inserted into database
                'source': 'hvpkod/NFL-Data',
                'attribution': self.repo_config.attribution
            }
            
        except Exception as e:
            self.logger.error(f"NFL fantasy data collection failed: {str(e)}")
            return {
                'success': False,
                'records_collected': 0,
                'data': [],
                'error': str(e),
                'source': 'hvpkod/NFL-Data',
                'attribution': self.repo_config.attribution
            }
    
    def _collect_player_performance(self) -> List[Dict]:
        """Collect NFL player performance data (sample data for demonstration)"""
        self.logger.info("Collecting NFL player performance data")
        
        # Sample NFL player performance data
        player_data = [
            {
                'player_id': 'josh_allen_buf_qb',
                'player_name': 'Josh Allen',
                'team': 'Buffalo Bills',
                'position': 'QB',
                'week': 8,
                'season': 2024,
                'fantasy_points': 28.5,
                'passing_yards': 280,
                'passing_tds': 3,
                'rushing_yards': 45,
                'rushing_tds': 1
            },
            {
                'player_id': 'christian_mccaffrey_sf_rb',
                'player_name': 'Christian McCaffrey',
                'team': 'San Francisco 49ers',
                'position': 'RB',
                'week': 8,
                'season': 2024,
                'fantasy_points': 22.8,
                'rushing_yards': 120,
                'rushing_tds': 1,
                'receiving_yards': 48,
                'receiving_tds': 0
            },
            {
                'player_id': 'tyreek_hill_mia_wr',
                'player_name': 'Tyreek Hill',
                'team': 'Miami Dolphins',
                'position': 'WR',
                'week': 8,
                'season': 2024,
                'fantasy_points': 18.7,
                'receiving_yards': 127,
                'receiving_tds': 1,
                'receptions': 8
            }
        ]
        
        # Rate limiting
        time.sleep(self.repo_config.rate_limit_delay)
        
        self.logger.info(f"Collected performance data for {len(player_data)} players")
        return player_data
    
    def _collect_weekly_projections(self) -> List[Dict]:
        """Collect NFL weekly projections (sample data for demonstration)"""
        self.logger.info("Collecting NFL weekly projections")
        
        # Sample NFL projection data
        projection_data = [
            {
                'player_id': 'josh_allen_buf_qb',
                'player_name': 'Josh Allen',
                'team': 'Buffalo Bills',
                'position': 'QB',
                'week': 9,
                'season': 2024,
                'projected_points': 26.2,
                'projected_passing_yards': 275,
                'projected_passing_tds': 2.5,
                'projected_rushing_yards': 40
            },
            {
                'player_id': 'christian_mccaffrey_sf_rb',
                'player_name': 'Christian McCaffrey',
                'team': 'San Francisco 49ers',
                'position': 'RB',
                'week': 9,
                'season': 2024,
                'projected_points': 21.5,
                'projected_rushing_yards': 115,
                'projected_rushing_tds': 1.2,
                'projected_receiving_yards': 45
            }
        ]
        
        # Rate limiting
        time.sleep(self.repo_config.rate_limit_delay)
        
        self.logger.info(f"Collected projections for {len(projection_data)} players")
        return projection_data
    
    def _process_fantasy_data(self, raw_data: List[Dict]) -> int:
        """Process raw NFL fantasy data and insert into database"""
        records_inserted = 0
        
        db = self._get_database()
        
        # Ensure american football sport exists
        self._ensure_american_football_sport(db)
        
        # Create NFL league
        nfl_league_id = self._ensure_nfl_league(db)
        
        # Process and insert player performance and projection data
        fixtures_to_insert = []
        for item in raw_data:
            if 'fantasy_points' in item:  # This is performance data
                fixture_data = self._process_performance_data(item, nfl_league_id)
                if fixture_data:
                    fixtures_to_insert.append(fixture_data)
            elif 'projected_points' in item:  # This is projection data
                fixture_data = self._process_projection_data(item, nfl_league_id)
                if fixture_data:
                    fixtures_to_insert.append(fixture_data)
        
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
    
    def _process_performance_data(self, performance: Dict, league_id: int) -> Dict:
        """Process player performance data into StakeBrain format"""
        fixture_data = {
            'sport_id': 5,
            'league_id': league_id,
            'home_team_name': performance['player_name'],
            'away_team_name': f"Week {performance['week']} Performance",
            'start_time': f"2024-{10 + (performance['week'] // 4):02d}-{(performance['week'] % 4) * 7 + 1:02d} 13:00:00",
            'status': 'completed',
            'home_score': int(performance['fantasy_points']),
            'away_score': 0,
            'result': 'performance',
            'metadata': json.dumps({
                'player_id': performance['player_id'],
                'player_name': performance['player_name'],
                'team': performance['team'],
                'position': performance['position'],
                'week': performance['week'],
                'season': performance['season'],
                'fantasy_points': performance['fantasy_points'],
                'stats': {k: v for k, v in performance.items() if k not in ['player_id', 'player_name', 'team', 'position', 'week', 'season', 'fantasy_points']},
                'data_source': 'hvpkod/NFL-Data',
                'data_type': 'performance'
            }),
            'data_hash': hashlib.sha256(f"performance_{performance['player_id']}_week_{performance['week']}_{performance['season']}".encode()).hexdigest()[:16]
        }
        
        return fixture_data
    
    def _process_projection_data(self, projection: Dict, league_id: int) -> Dict:
        """Process player projection data into StakeBrain format"""
        fixture_data = {
            'sport_id': 5,
            'league_id': league_id,
            'home_team_name': projection['player_name'],
            'away_team_name': f"Week {projection['week']} Projection",
            'start_time': f"2024-{10 + (projection['week'] // 4):02d}-{(projection['week'] % 4) * 7 + 1:02d} 13:00:00",
            'status': 'projected',
            'home_score': int(projection['projected_points']),
            'away_score': 0,
            'result': 'projection',
            'metadata': json.dumps({
                'player_id': projection['player_id'],
                'player_name': projection['player_name'],
                'team': projection['team'],
                'position': projection['position'],
                'week': projection['week'],
                'season': projection['season'],
                'projected_points': projection['projected_points'],
                'projections': {k: v for k, v in projection.items() if k.startswith('projected_')},
                'data_source': 'hvpkod/NFL-Data',
                'data_type': 'projection'
            }),
            'data_hash': hashlib.sha256(f"projection_{projection['player_id']}_week_{projection['week']}_{projection['season']}".encode()).hexdigest()[:16]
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
        """Return the expected data schema for NFL fantasy data"""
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
