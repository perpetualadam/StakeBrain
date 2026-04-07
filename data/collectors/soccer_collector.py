"""
Soccer data collector for openfootball/football.json repository.

Collects soccer fixtures, results, and team data from the openfootball GitHub repository.
Data is provided under CC0-1.0 (Public Domain) license.

Repository: https://github.com/openfootball/football.json
License: CC0-1.0 (Public Domain)
Attribution: Data provided by openfootball.github.io
"""

import json
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import pandas as pd

try:
    from .base_collector import BaseDataCollector, DataCollectionError
except ImportError:
    from data.collectors.base_collector import BaseDataCollector, DataCollectionError


class SoccerDataCollector(BaseDataCollector):
    """
    Collector for soccer data from openfootball/football.json repository.
    
    Supports major European leagues:
    - English Premier League (en.1)
    - Spanish La Liga (es.1) 
    - German Bundesliga (de.1)
    - Italian Serie A (it.1)
    - French Ligue 1 (fr.1)
    """
    
    def __init__(self, db_path: str = None):
        super().__init__('openfootball', db_path)
        
        # League configurations
        self.leagues = {
            'en.1': {
                'name': 'Premier League',
                'country': 'England',
                'sport_id': 2,  # Soccer sport ID in StakeBrain
                'seasons': ['2023-24', '2024-25', '2025-26']
            },
            'es.1': {
                'name': 'La Liga',
                'country': 'Spain', 
                'sport_id': 2,
                'seasons': ['2023-24', '2024-25', '2025-26']
            },
            'de.1': {
                'name': 'Bundesliga',
                'country': 'Germany',
                'sport_id': 2,
                'seasons': ['2023-24', '2024-25', '2025-26']
            },
            'it.1': {
                'name': 'Serie A',
                'country': 'Italy',
                'sport_id': 2,
                'seasons': ['2023-24', '2024-25', '2025-26']
            },
            'fr.1': {
                'name': 'Ligue 1',
                'country': 'France',
                'sport_id': 2,
                'seasons': ['2023-24', '2024-25', '2025-26']
            }
        }
        
        # Team name mapping cache
        self.team_mapping = {}
        self.existing_teams = {}
    
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """Define expected data schemas for validation."""
        return {
            'fixtures': {
                'home_team_id': int,
                'away_team_id': int,
                'start_time': str,
                'status': str,
                'sport_id': int,
                'league_id': int,
                'metadata': str
            },
            'teams': {
                'name': str,
                'sport_id': int,
                'league_id': int,
                'country': str
            }
        }
    
    def _load_existing_teams(self):
        """Load existing teams from database for mapping."""
        if self.existing_teams:
            return  # Already loaded
        
        try:
            db = self._get_database()
            cursor = db.connection.cursor()
            
            cursor.execute("""
                SELECT id, name, sport_id 
                FROM teams 
                WHERE sport_id = 2
            """)
            
            for team_id, name, sport_id in cursor.fetchall():
                self.existing_teams[name.lower()] = {
                    'id': team_id,
                    'name': name,
                    'sport_id': sport_id
                }
            
            self.logger.info(f"Loaded {len(self.existing_teams)} existing soccer teams")
            
        except Exception as e:
            self.logger.error(f"Failed to load existing teams: {e}")
            self.existing_teams = {}
    
    def _normalize_team_name(self, name: str) -> str:
        """Normalize team name for matching."""
        # Remove common prefixes/suffixes
        name = re.sub(r'^(FC|CF|AC|AS|SC|RC|Real|Club)\s+', '', name, flags=re.IGNORECASE)
        name = re.sub(r'\s+(FC|CF|AC|AS|SC|RC)$', '', name, flags=re.IGNORECASE)
        
        # Remove special characters and normalize spacing
        name = re.sub(r'[^\w\s]', '', name)
        name = re.sub(r'\s+', ' ', name).strip()
        
        return name.lower()
    
    def _find_team_match(self, team_name: str) -> Optional[Dict[str, Any]]:
        """Find matching team in existing database."""
        normalized = self._normalize_team_name(team_name)
        
        # Direct match
        if normalized in self.existing_teams:
            return self.existing_teams[normalized]
        
        # Fuzzy matching
        for existing_name, team_data in self.existing_teams.items():
            if normalized in existing_name or existing_name in normalized:
                return team_data
        
        # Check common name variations
        variations = [
            normalized.replace(' united', ''),
            normalized.replace(' city', ''),
            normalized.replace(' town', ''),
            normalized + ' fc',
            normalized + ' cf'
        ]
        
        for variation in variations:
            if variation in self.existing_teams:
                return self.existing_teams[variation]
        
        return None
    
    def _get_or_create_league(self, league_code: str) -> int:
        """Get or create league and return ID."""
        league_config = self.leagues[league_code]

        try:
            db = self._get_database()
            cursor = db.connection.cursor()

            # Try to find existing league
            cursor.execute("""
                SELECT id FROM leagues
                WHERE name = ? AND sport_id = ?
            """, (league_config['name'], league_config['sport_id']))

            result = cursor.fetchone()
            if result:
                return result[0]

            # Create new league
            cursor.execute("""
                INSERT INTO leagues (sport_id, name, country)
                VALUES (?, ?, ?)
            """, (
                league_config['sport_id'],
                league_config['name'],
                league_config['country']
            ))

            league_id = cursor.lastrowid
            db.connection.commit()

            self.logger.info(f"Created new league: {league_config['name']} (ID: {league_id})")
            return league_id

        except Exception as e:
            self.logger.error(f"Failed to create league {league_config['name']}: {e}")
            return None

    def _get_or_create_team(self, team_name: str, league_code: str) -> int:
        """Get existing team ID or create new team."""
        # Check cache first
        cache_key = f"{team_name}_{league_code}"
        if cache_key in self.team_mapping:
            return self.team_mapping[cache_key]

        # Try to find existing team
        existing_team = self._find_team_match(team_name)
        if existing_team:
            self.team_mapping[cache_key] = existing_team['id']
            self.logger.debug(f"Mapped '{team_name}' to existing team '{existing_team['name']}' (ID: {existing_team['id']})")
            return existing_team['id']

        # Get or create league
        league_id = self._get_or_create_league(league_code)
        if not league_id:
            return None

        # Create new team
        league_config = self.leagues[league_code]
        team_data = {
            'name': team_name,
            'sport_id': league_config['sport_id'],
            'league_id': league_id,
            'country': league_config['country']
        }

        # Generate hash for duplicate detection
        hash_fields = ['name', 'sport_id', 'league_id']
        team_hash = self._generate_record_hash(team_data, hash_fields)

        if self._check_duplicate('teams', team_hash):
            self.logger.warning(f"Duplicate team detected: {team_name}")
            return None

        # Validate data
        if not self._validate_data(team_data, self.get_data_schema()['teams']):
            self.logger.error(f"Invalid team data: {team_data}")
            return None

        try:
            db = self._get_database()
            cursor = db.connection.cursor()

            team_data['data_hash'] = team_hash

            cursor.execute("""
                INSERT INTO teams (name, sport_id, league_id, country, data_hash)
                VALUES (?, ?, ?, ?, ?)
            """, (
                team_data['name'],
                team_data['sport_id'],
                team_data['league_id'],
                team_data['country'],
                team_data['data_hash']
            ))

            team_id = cursor.lastrowid
            db.connection.commit()

            self.team_mapping[cache_key] = team_id
            self.stats['records_inserted'] += 1

            self.logger.info(f"Created new team: {team_name} (ID: {team_id})")
            return team_id

        except Exception as e:
            self.logger.error(f"Failed to create team {team_name}: {e}")
            return None
    
    def _fetch_league_data(self, league_code: str, season: str) -> Optional[Dict[str, Any]]:
        """Fetch data for a specific league and season."""
        url = f"{self.repo_config.url}/{season}/{league_code}.json"
        
        try:
            response = self._make_request(url)
            data = response.json()
            
            self.logger.info(f"Fetched {league_code} {season}: {len(data.get('matches', []))} matches")
            return data
            
        except Exception as e:
            self.logger.warning(f"Failed to fetch {league_code} {season}: {e}")
            return None
    
    def _parse_match_date(self, date_str: str, time_str: str = None) -> Optional[datetime]:
        """Parse match date and time into UTC datetime."""
        try:
            if time_str:
                datetime_str = f"{date_str} {time_str}"
                dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
            else:
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                dt = dt.replace(hour=15, minute=0)  # Default to 3 PM
            
            # Assume UTC for now (could be enhanced with timezone mapping)
            dt = dt.replace(tzinfo=timezone.utc)
            return dt
            
        except ValueError as e:
            self.logger.warning(f"Failed to parse date '{date_str}' '{time_str}': {e}")
            return None
    
    def _process_league_matches(self, league_code: str, season: str, data: Dict[str, Any]) -> int:
        """Process matches for a specific league."""
        matches = data.get('matches', [])
        processed_count = 0
        
        league_config = self.leagues[league_code]
        
        for match in matches:
            try:
                self.stats['records_processed'] += 1
                
                # Extract match data
                team1 = match.get('team1')
                team2 = match.get('team2')
                date_str = match.get('date')
                time_str = match.get('time')
                round_info = match.get('round', 'Unknown')
                
                if not all([team1, team2, date_str]):
                    self.logger.warning(f"Incomplete match data: {match}")
                    continue
                
                # Get or create teams
                home_team_id = self._get_or_create_team(team1, league_code)
                away_team_id = self._get_or_create_team(team2, league_code)
                
                if not home_team_id or not away_team_id:
                    self.logger.warning(f"Failed to resolve teams for match: {team1} vs {team2}")
                    continue
                
                # Parse match datetime
                start_time = self._parse_match_date(date_str, time_str)
                if not start_time:
                    continue
                
                # Determine match status
                score = match.get('score', {})
                if score.get('ft'):  # Full time score exists
                    status = 'FINISHED'
                elif start_time < datetime.now(timezone.utc):
                    status = 'FINISHED'  # Past match without score
                else:
                    status = 'TIMED'  # Future match
                
                # Get league ID
                league_id = self._get_or_create_league(league_code)
                if not league_id:
                    continue

                # Create fixture metadata
                metadata = {
                    'season': season,
                    'round': round_info,
                    'league_name': league_config['name'],
                    'source': 'openfootball'
                }

                # Add score if available
                score = match.get('score', {})
                if score:
                    metadata['score'] = score

                # Create fixture data
                fixture_data = {
                    'home_team_id': home_team_id,
                    'away_team_id': away_team_id,
                    'start_time': start_time.isoformat(),
                    'status': status,
                    'sport_id': league_config['sport_id'],
                    'league_id': league_id,
                    'metadata': json.dumps(metadata)
                }
                
                # Generate hash for duplicate detection
                hash_fields = ['home_team_id', 'away_team_id', 'start_time']
                fixture_hash = self._generate_record_hash(fixture_data, hash_fields)
                
                if self._check_duplicate('fixtures', fixture_hash):
                    continue  # Skip duplicate
                
                # Validate data
                if not self._validate_data(fixture_data, self.get_data_schema()['fixtures']):
                    continue
                
                # Insert fixture
                db = self._get_database()
                cursor = db.connection.cursor()
                
                fixture_data['data_hash'] = fixture_hash
                
                cursor.execute("""
                    INSERT INTO fixtures (
                        home_team_id, away_team_id, start_time, status, sport_id,
                        league_id, metadata, data_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    fixture_data['home_team_id'],
                    fixture_data['away_team_id'],
                    fixture_data['start_time'],
                    fixture_data['status'],
                    fixture_data['sport_id'],
                    fixture_data['league_id'],
                    fixture_data['metadata'],
                    fixture_data['data_hash']
                ))
                
                db.connection.commit()
                self.stats['records_inserted'] += 1
                processed_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to process match {match}: {e}")
                self.stats['errors_encountered'] += 1
                continue
        
        return processed_count
    
    def collect_data(self) -> Dict[str, Any]:
        """Main data collection method."""
        self.start_collection()
        
        try:
            # Load existing teams for mapping
            self._load_existing_teams()
            
            total_matches = 0
            
            # Process each league and season
            for league_code, league_config in self.leagues.items():
                self.logger.info(f"Processing {league_config['name']} ({league_code})")
                
                for season in league_config['seasons']:
                    data = self._fetch_league_data(league_code, season)
                    if data:
                        matches_processed = self._process_league_matches(league_code, season, data)
                        total_matches += matches_processed
                        self.logger.info(f"Processed {matches_processed} matches for {league_code} {season}")
            
            results = {
                'success': True,
                'total_matches_processed': total_matches,
                'teams_created': len(self.team_mapping),
                'statistics': self.stats
            }
            
            self.logger.info(f"Soccer data collection completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"Soccer data collection failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'statistics': self.stats
            }
        
        finally:
            self.end_collection()
