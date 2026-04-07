"""
WTA Tennis data collector for JeffSackmann/tennis_wta repository.

Collects WTA player data, rankings, and match results from Jeff Sackmann's tennis_wta GitHub repository.
Data is provided under Creative Commons Attribution-NonCommercial-ShareAlike 4.0 license.

Repository: https://github.com/JeffSackmann/tennis_wta
License: CC BY-NC-SA 4.0
Attribution: Data provided by Jeff Sackmann (tennis_wta)
"""

import csv
import io
import json
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import pandas as pd

try:
    from .base_collector import BaseDataCollector, DataCollectionError
except ImportError:
    from data.collectors.base_collector import BaseDataCollector, DataCollectionError


class TennisWTACollector(BaseDataCollector):
    """
    Collector for WTA tennis data from JeffSackmann/tennis_wta repository.
    
    Collects:
    - Player biographical data (wta_players.csv)
    - Current rankings (wta_rankings_current.csv)
    - Match results (wta_matches_YYYY.csv)
    - ITF and qualifying matches (wta_matches_qual_itf_YYYY.csv)
    """
    
    def __init__(self, db_path: str = None):
        super().__init__('tennis_wta', db_path)
        
        # Tennis sport ID in StakeBrain
        self.sport_id = 1
        
        # Years to collect match data for
        self.years_to_collect = [2023, 2024, 2025]
        
        # Player mapping cache
        self.player_mapping = {}
        self.existing_players = {}
        
        # Tournament mapping cache
        self.tournament_mapping = {}
    
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """Define expected data schemas for validation."""
        return {
            'players': {
                'player_id': str,
                'first_name': str,
                'last_name': str,
                'hand': str,
                'birth_date': str,
                'country_code': str
            },
            'fixtures': {
                'player1_name': str,
                'player2_name': str,
                'start_time': str,
                'status': str,
                'sport_id': int,
                'metadata': str
            },
            'rankings': {
                'player_id': str,
                'ranking': int,
                'ranking_points': int,
                'ranking_date': str
            }
        }
    
    def _load_existing_players(self):
        """Load existing tennis players from database."""
        if self.existing_players:
            return  # Already loaded
        
        try:
            db = self._get_database()
            cursor = db.connection.cursor()
            
            # Get tennis fixtures to extract player names
            cursor.execute("""
                SELECT DISTINCT player1_name, player2_name
                FROM fixtures 
                WHERE sport_id = 1 
                AND player1_name IS NOT NULL 
                AND player2_name IS NOT NULL
            """)
            
            for player1, player2 in cursor.fetchall():
                if player1:
                    self.existing_players[player1.lower()] = player1
                if player2:
                    self.existing_players[player2.lower()] = player2
            
            self.logger.info(f"Loaded {len(self.existing_players)} existing tennis players")
            
        except Exception as e:
            self.logger.error(f"Failed to load existing players: {e}")
            self.existing_players = {}
    
    def _normalize_player_name(self, first_name: str, last_name: str) -> str:
        """Normalize player name for matching."""
        # Handle missing names
        if not first_name or not last_name:
            return ""
        
        # Remove special characters and normalize spacing
        first_name = re.sub(r'[^\w\s]', '', first_name).strip()
        last_name = re.sub(r'[^\w\s]', '', last_name).strip()
        
        # Create full name
        full_name = f"{first_name} {last_name}"
        return full_name.lower()
    
    def _find_player_match(self, player_name: str) -> Optional[str]:
        """Find matching player in existing database."""
        normalized = player_name.lower()
        
        # Direct match
        if normalized in self.existing_players:
            return self.existing_players[normalized]
        
        # Fuzzy matching (check if names contain each other)
        for existing_name in self.existing_players.keys():
            if normalized in existing_name or existing_name in normalized:
                return self.existing_players[existing_name]
        
        return None
    
    def _fetch_csv_data(self, filename: str) -> Optional[List[Dict[str, str]]]:
        """Fetch CSV data from repository."""
        url = f"{self.repo_config.url}/{filename}"
        
        try:
            response = self._make_request(url)
            
            # Parse CSV
            csv_data = []
            csv_reader = csv.DictReader(io.StringIO(response.text))
            
            for row in csv_reader:
                csv_data.append(row)
            
            self.logger.info(f"Fetched {filename}: {len(csv_data)} records")
            return csv_data
            
        except Exception as e:
            self.logger.warning(f"Failed to fetch {filename}: {e}")
            return None
    
    def _process_players_data(self) -> int:
        """Process WTA players data."""
        players_data = self._fetch_csv_data('wta_players.csv')
        if not players_data:
            return 0
        
        processed_count = 0
        
        for player_row in players_data:
            try:
                self.stats['records_processed'] += 1
                
                # Extract player data
                player_id = player_row.get('player_id', '').strip()
                first_name = player_row.get('name_first', '').strip()
                last_name = player_row.get('name_last', '').strip()
                hand = player_row.get('hand', '').strip()
                birth_date = player_row.get('birth_date', '').strip()
                country_code = player_row.get('ioc', '').strip()
                
                if not all([player_id, first_name, last_name]):
                    continue
                
                # Create player data
                player_data = {
                    'player_id': player_id,
                    'first_name': first_name,
                    'last_name': last_name,
                    'hand': hand or 'Unknown',
                    'birth_date': birth_date or None,
                    'country_code': country_code or 'Unknown'
                }
                
                # Generate hash for duplicate detection
                hash_fields = ['player_id', 'first_name', 'last_name']
                player_hash = self._generate_record_hash(player_data, hash_fields)
                
                if self._check_duplicate('wta_players', player_hash):
                    continue  # Skip duplicate
                
                # Store in mapping for later use
                full_name = self._normalize_player_name(first_name, last_name)
                if full_name:
                    self.player_mapping[player_id] = f"{first_name} {last_name}"
                
                processed_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to process player {player_row}: {e}")
                self.stats['errors_encountered'] += 1
                continue
        
        self.logger.info(f"Processed {processed_count} WTA players")
        return processed_count
    
    def _process_rankings_data(self) -> int:
        """Process WTA rankings data."""
        rankings_data = self._fetch_csv_data('wta_rankings_current.csv')
        if not rankings_data:
            return 0
        
        processed_count = 0
        
        for ranking_row in rankings_data:
            try:
                self.stats['records_processed'] += 1
                
                # Extract ranking data
                ranking_date = ranking_row.get('ranking_date', '').strip()
                ranking = ranking_row.get('ranking', '').strip()
                player_id = ranking_row.get('player_id', '').strip()
                ranking_points = ranking_row.get('ranking_points', '').strip()
                
                if not all([ranking_date, ranking, player_id]):
                    continue
                
                # Parse numeric values
                try:
                    ranking_num = int(ranking)
                    points_num = int(ranking_points) if ranking_points else 0
                except ValueError:
                    continue
                
                # Create ranking data
                ranking_data = {
                    'player_id': player_id,
                    'ranking': ranking_num,
                    'ranking_points': points_num,
                    'ranking_date': ranking_date
                }
                
                # Generate hash for duplicate detection
                hash_fields = ['player_id', 'ranking_date']
                ranking_hash = self._generate_record_hash(ranking_data, hash_fields)
                
                if self._check_duplicate('wta_rankings', ranking_hash):
                    continue  # Skip duplicate
                
                processed_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to process ranking {ranking_row}: {e}")
                self.stats['errors_encountered'] += 1
                continue
        
        self.logger.info(f"Processed {processed_count} WTA rankings")
        return processed_count
    
    def _parse_match_date(self, date_str: str) -> Optional[datetime]:
        """Parse match date into UTC datetime."""
        try:
            # WTA dates are in YYYYMMDD format
            if len(date_str) == 8 and date_str.isdigit():
                year = int(date_str[:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                
                dt = datetime(year, month, day, 12, 0)  # Default to noon
                dt = dt.replace(tzinfo=timezone.utc)
                return dt
            
        except ValueError as e:
            self.logger.warning(f"Failed to parse date '{date_str}': {e}")
        
        return None
    
    def _process_matches_data(self, year: int, match_type: str = 'main') -> int:
        """Process WTA matches data for a specific year and type."""
        if match_type == 'main':
            filename = f'wta_matches_{year}.csv'
        else:
            filename = f'wta_matches_qual_itf_{year}.csv'
        
        matches_data = self._fetch_csv_data(filename)
        if not matches_data:
            return 0
        
        processed_count = 0
        
        for match_row in matches_data:
            try:
                self.stats['records_processed'] += 1
                
                # Extract match data
                tourney_date = match_row.get('tourney_date', '').strip()
                tourney_name = match_row.get('tourney_name', '').strip()
                surface = match_row.get('surface', '').strip()
                draw_size = match_row.get('draw_size', '').strip()
                tourney_level = match_row.get('tourney_level', '').strip()
                
                winner_id = match_row.get('winner_id', '').strip()
                loser_id = match_row.get('loser_id', '').strip()
                winner_name = match_row.get('winner_name', '').strip()
                loser_name = match_row.get('loser_name', '').strip()
                
                score = match_row.get('score', '').strip()
                best_of = match_row.get('best_of', '').strip()
                round_info = match_row.get('round', '').strip()
                minutes = match_row.get('minutes', '').strip()
                
                if not all([tourney_date, winner_name, loser_name]):
                    continue
                
                # Parse match date
                start_time = self._parse_match_date(tourney_date)
                if not start_time:
                    continue
                
                # Determine match status
                if start_time < datetime.now(timezone.utc):
                    status = 'FINISHED'
                else:
                    status = 'TIMED'
                
                # Create match metadata
                metadata = {
                    'tournament': tourney_name,
                    'surface': surface,
                    'draw_size': draw_size,
                    'level': tourney_level,
                    'round': round_info,
                    'best_of': best_of,
                    'score': score,
                    'minutes': minutes,
                    'winner_id': winner_id,
                    'loser_id': loser_id,
                    'match_type': match_type,
                    'source': 'tennis_wta'
                }
                
                # Create fixture data
                fixture_data = {
                    'player1_name': winner_name,  # Winner listed first
                    'player2_name': loser_name,
                    'start_time': start_time.isoformat(),
                    'status': status,
                    'sport_id': self.sport_id,
                    'metadata': json.dumps(metadata)
                }
                
                # Generate hash for duplicate detection
                hash_fields = ['player1_name', 'player2_name', 'start_time']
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
                        player1_name, player2_name, start_time, status, sport_id,
                        metadata, data_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    fixture_data['player1_name'],
                    fixture_data['player2_name'],
                    fixture_data['start_time'],
                    fixture_data['status'],
                    fixture_data['sport_id'],
                    fixture_data['metadata'],
                    fixture_data['data_hash']
                ))
                
                db.connection.commit()
                self.stats['records_inserted'] += 1
                processed_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to process match {match_row}: {e}")
                self.stats['errors_encountered'] += 1
                continue
        
        return processed_count
    
    def collect_data(self) -> Dict[str, Any]:
        """Main data collection method."""
        self.start_collection()
        
        try:
            # Load existing players for mapping
            self._load_existing_players()
            
            total_players = 0
            total_rankings = 0
            total_matches = 0
            
            # Process players data
            self.logger.info("Processing WTA players data")
            total_players = self._process_players_data()
            
            # Process rankings data
            self.logger.info("Processing WTA rankings data")
            total_rankings = self._process_rankings_data()
            
            # Process matches data for each year
            for year in self.years_to_collect:
                # Main tour matches
                self.logger.info(f"Processing WTA main tour matches for {year}")
                main_matches = self._process_matches_data(year, 'main')
                total_matches += main_matches
                
                # ITF and qualifying matches
                self.logger.info(f"Processing WTA ITF/qualifying matches for {year}")
                itf_matches = self._process_matches_data(year, 'itf_qual')
                total_matches += itf_matches
                
                self.logger.info(f"Processed {main_matches + itf_matches} total matches for {year}")
            
            results = {
                'success': True,
                'total_players_processed': total_players,
                'total_rankings_processed': total_rankings,
                'total_matches_processed': total_matches,
                'statistics': self.stats
            }
            
            self.logger.info(f"WTA data collection completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"WTA data collection failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'statistics': self.stats
            }
        
        finally:
            self.end_collection()
