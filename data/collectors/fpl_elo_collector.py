#!/usr/bin/env python3
"""
FPL Elo Collector for StakeBrain.
Collects Fantasy Premier League Elo ratings and player statistics from olbauday/FPL-Elo-Insights repository.
"""

import json
import requests
import pandas as pd
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from io import StringIO
from .base_collector import BaseDataCollector


class FPLEloCollector(BaseDataCollector):
    """Collector for olbauday/FPL-Elo-Insights Fantasy Premier League data."""

    def __init__(self, db_path: str = None):
        super().__init__('fpl_elo', db_path)
        self.base_url = f"{self.repo_config.url}/data/2025-2026"
        self.sport_id = 2  # Soccer
        
        # Data file URLs
        self.teams_url = f"{self.base_url}/teams.csv"
        self.players_url = f"{self.base_url}/players.csv"
        self.playerstats_url = f"{self.base_url}/playerstats.csv"
        
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """Define expected data schemas for validation."""
        return {
            'fixtures': {
                'sport_id': int,
                'league_id': int,
                'home_team_id': int,
                'player1_name': str,
                'event_name': str,
                'start_time': str,
                'status': str,
                'metadata': str
            },
            'teams': {
                'name': str,
                'sport_id': int,
                'league_id': int,
                'country': str
            },
            'leagues': {
                'name': str,
                'sport_id': int,
                'country': str
            }
        }

    def collect_data(self) -> Dict[str, Any]:
        """Collect FPL Elo ratings and player statistics."""
        try:
            self.logger.info("Fetching FPL Elo data from repository")
            
            # Collect teams data first
            teams_data = self._collect_teams_data()
            
            # Collect players data
            players_data = self._collect_players_data()
            
            # Collect player statistics
            playerstats_data = self._collect_playerstats_data()
            
            # Combine all data
            all_fixtures = []
            all_fixtures.extend(teams_data)
            all_fixtures.extend(players_data)
            all_fixtures.extend(playerstats_data)
            
            self.logger.info(f"Collected {len(all_fixtures)} FPL records total")

            return {
                'success': True,
                'records_collected': len(all_fixtures),
                'data': all_fixtures,
                'source': 'olbauday/FPL-Elo-Insights',
                'attribution': self.repo_config.attribution
            }
            
        except Exception as e:
            self.logger.error(f"Failed to collect FPL data: {e}")
            return {'success': False, 'error': str(e), 'records_collected': 0}
    
    def _collect_teams_data(self) -> List[Dict[str, Any]]:
        """Collect team Elo ratings and statistics."""
        try:
            self.logger.info("Fetching teams data")
            
            response = requests.get(self.teams_url, timeout=30)
            response.raise_for_status()
            
            # Parse CSV data
            teams_df = pd.read_csv(StringIO(response.text))
            
            # Get or create Premier League
            league_id = self._get_or_create_league("Premier League")
            
            fixtures = []
            
            for _, team_row in teams_df.iterrows():
                team_name = team_row.get('name', '').strip()
                if not team_name:
                    continue
                
                # Create team entry if needed
                team_id = self._get_or_create_team(team_name, league_id)
                
                # Create team statistics "fixture"
                fixture_data = {
                    'sport_id': self.sport_id,
                    'league_id': league_id,
                    'home_team_id': team_id,
                    'away_team_id': None,
                    'player1_name': None,
                    'player2_name': None,
                    'event_name': f"FPL Team Statistics - {team_name}",
                    'start_time': datetime.now(timezone.utc),
                    'status': 'completed',
                    'home_score': None,
                    'away_score': None,
                    'result': None,
                    'metadata': json.dumps({
                        'type': 'fpl_team_stats',
                        'fpl_code': int(team_row.get('code', 0)),
                        'fpl_id': int(team_row.get('id', 0)),
                        'short_name': team_row.get('short_name', ''),
                        'strength': int(team_row.get('strength', 0)),
                        'strength_overall_home': int(team_row.get('strength_overall_home', 0)),
                        'strength_overall_away': int(team_row.get('strength_overall_away', 0)),
                        'strength_attack_home': int(team_row.get('strength_attack_home', 0)),
                        'strength_attack_away': int(team_row.get('strength_attack_away', 0)),
                        'strength_defence_home': int(team_row.get('strength_defence_home', 0)),
                        'strength_defence_away': int(team_row.get('strength_defence_away', 0)),
                        'elo_rating': float(team_row.get('elo', 0)),
                        'pulse_id': int(team_row.get('pulse_id', 0)),
                        'fotmob_name': team_row.get('fotmob_name', ''),
                        'source': 'olbauday/FPL-Elo-Insights',
                        'license': 'CC BY-NC-SA 4.0',
                        'attribution_required': True
                    })
                }
                
                fixtures.append(fixture_data)
            
            self.logger.info(f"Collected {len(fixtures)} team records")
            return fixtures
            
        except Exception as e:
            self.logger.error(f"Failed to collect teams data: {e}")
            return []
    
    def _collect_players_data(self) -> List[Dict[str, Any]]:
        """Collect player information."""
        try:
            self.logger.info("Fetching players data")
            
            response = requests.get(self.players_url, timeout=30)
            response.raise_for_status()
            
            # Parse CSV data
            players_df = pd.read_csv(StringIO(response.text))
            
            # Get Premier League ID
            league_id = self._get_or_create_league("Premier League")
            
            fixtures = []
            
            for _, player_row in players_df.iterrows():
                player_name = f"{player_row.get('first_name', '')} {player_row.get('second_name', '')}".strip()
                web_name = player_row.get('web_name', '').strip()
                
                if not player_name and not web_name:
                    continue
                
                display_name = web_name if web_name else player_name
                
                # Get team information
                team_code = player_row.get('team_code', 0)
                team_id = self._get_team_by_fpl_code(team_code, league_id)
                
                # Create player statistics "fixture"
                fixture_data = {
                    'sport_id': self.sport_id,
                    'league_id': league_id,
                    'home_team_id': team_id,
                    'away_team_id': None,
                    'player1_name': display_name,
                    'player2_name': None,
                    'event_name': f"FPL Player Data - {display_name}",
                    'start_time': datetime.now(timezone.utc),
                    'status': 'completed',
                    'home_score': None,
                    'away_score': None,
                    'result': None,
                    'metadata': json.dumps({
                        'type': 'fpl_player_data',
                        'player_code': int(player_row.get('player_code', 0)),
                        'player_id': int(player_row.get('player_id', 0)),
                        'first_name': player_row.get('first_name', ''),
                        'second_name': player_row.get('second_name', ''),
                        'web_name': web_name,
                        'team_code': int(team_code),
                        'position': player_row.get('position', ''),
                        'source': 'olbauday/FPL-Elo-Insights',
                        'license': 'CC BY-NC-SA 4.0',
                        'attribution_required': True
                    })
                }
                
                fixtures.append(fixture_data)
            
            self.logger.info(f"Collected {len(fixtures)} player records")
            return fixtures
            
        except Exception as e:
            self.logger.error(f"Failed to collect players data: {e}")
            return []
    
    def _collect_playerstats_data(self) -> List[Dict[str, Any]]:
        """Collect detailed player statistics."""
        try:
            self.logger.info("Fetching player statistics data")
            
            response = requests.get(self.playerstats_url, timeout=30)
            response.raise_for_status()
            
            # Parse CSV data
            playerstats_df = pd.read_csv(StringIO(response.text))
            
            # Get Premier League ID
            league_id = self._get_or_create_league("Premier League")
            
            fixtures = []
            
            for _, stats_row in playerstats_df.iterrows():
                player_name = stats_row.get('web_name', '').strip()
                if not player_name:
                    continue
                
                # Get team information
                team_code = stats_row.get('team_code', 0)
                team_id = self._get_team_by_fpl_code(team_code, league_id)
                
                # Create player statistics "fixture"
                fixture_data = {
                    'sport_id': self.sport_id,
                    'league_id': league_id,
                    'home_team_id': team_id,
                    'away_team_id': None,
                    'player1_name': player_name,
                    'player2_name': None,
                    'event_name': f"FPL Player Stats - {player_name}",
                    'start_time': datetime.now(timezone.utc),
                    'status': 'completed',
                    'home_score': None,
                    'away_score': None,
                    'result': None,
                    'metadata': json.dumps({
                        'type': 'fpl_player_stats',
                        'player_id': int(stats_row.get('player_id', 0)),
                        'web_name': player_name,
                        'team_code': int(team_code),
                        'position': stats_row.get('position', ''),
                        'total_points': int(stats_row.get('total_points', 0)),
                        'minutes': int(stats_row.get('minutes', 0)),
                        'goals_scored': int(stats_row.get('goals_scored', 0)),
                        'assists': int(stats_row.get('assists', 0)),
                        'clean_sheets': int(stats_row.get('clean_sheets', 0)),
                        'goals_conceded': int(stats_row.get('goals_conceded', 0)),
                        'own_goals': int(stats_row.get('own_goals', 0)),
                        'penalties_saved': int(stats_row.get('penalties_saved', 0)),
                        'penalties_missed': int(stats_row.get('penalties_missed', 0)),
                        'yellow_cards': int(stats_row.get('yellow_cards', 0)),
                        'red_cards': int(stats_row.get('red_cards', 0)),
                        'saves': int(stats_row.get('saves', 0)),
                        'bonus': int(stats_row.get('bonus', 0)),
                        'bps': int(stats_row.get('bps', 0)),
                        'influence': float(stats_row.get('influence', 0)),
                        'creativity': float(stats_row.get('creativity', 0)),
                        'threat': float(stats_row.get('threat', 0)),
                        'ict_index': float(stats_row.get('ict_index', 0)),
                        'source': 'olbauday/FPL-Elo-Insights',
                        'license': 'CC BY-NC-SA 4.0',
                        'attribution_required': True
                    })
                }
                
                fixtures.append(fixture_data)
            
            self.logger.info(f"Collected {len(fixtures)} player statistics records")
            return fixtures
            
        except Exception as e:
            self.logger.error(f"Failed to collect player statistics: {e}")
            return []
    
    def _get_or_create_league(self, league_name: str) -> int:
        """Get or create league ID for the given league name."""
        db = self._get_database()
        cursor = db.connection.cursor()
        cursor.execute(
            "SELECT id FROM leagues WHERE name = ? AND sport_id = ?",
            (league_name, self.sport_id)
        )
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create new league
        cursor.execute(
            "INSERT INTO leagues (name, sport_id, country, created_at) VALUES (?, ?, ?, ?)",
            (league_name, self.sport_id, "England", datetime.now(timezone.utc))
        )
        db.connection.commit()
        return cursor.lastrowid
    
    def _get_or_create_team(self, team_name: str, league_id: int) -> int:
        """Get or create team ID for the given team name."""
        db = self._get_database()
        cursor = db.connection.cursor()
        cursor.execute(
            "SELECT id FROM teams WHERE name = ? AND sport_id = ? AND league_id = ?",
            (team_name, self.sport_id, league_id)
        )
        result = cursor.fetchone()
        
        if result:
            return result[0]
        
        # Create new team
        cursor.execute(
            "INSERT INTO teams (name, sport_id, league_id, country, created_at) VALUES (?, ?, ?, ?, ?)",
            (team_name, self.sport_id, league_id, "England", datetime.now(timezone.utc))
        )
        db.connection.commit()
        return cursor.lastrowid
    
    def _get_team_by_fpl_code(self, team_code: int, league_id: int) -> Optional[int]:
        """Get team ID by FPL team code."""
        if not team_code:
            return None

        db = self._get_database()
        cursor = db.connection.cursor()
        cursor.execute("""
            SELECT t.id FROM teams t
            JOIN fixtures f ON t.id = f.home_team_id
            WHERE t.league_id = ? AND t.sport_id = ?
            AND json_extract(f.metadata, '$.fpl_code') = ?
            LIMIT 1
        """, (league_id, self.sport_id, str(team_code)))
        
        result = cursor.fetchone()
        return result[0] if result else None
    
    def get_attribution_info(self) -> Dict[str, str]:
        """Return attribution information for this data source."""
        return {
            'source': 'olbauday/FPL-Elo-Insights',
            'license': 'CC BY-NC-SA 4.0',
            'url': 'https://github.com/olbauday/FPL-Elo-Insights',
            'description': 'The ultimate FPL dataset including detailed match stats, dynamic team Elo ratings, and full coverage',
            'attribution_required': True,
            'attribution_text': 'Data from olbauday/FPL-Elo-Insights (CC BY-NC-SA 4.0)'
        }
