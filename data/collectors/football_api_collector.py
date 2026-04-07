#!/usr/bin/env python3
"""
Football API Collector for StakeBrain.
Collects league standings and team statistics from akshdeepsingh7/football-api repository.
"""

import json
import requests
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from .base_collector import BaseDataCollector


class FootballAPICollector(BaseDataCollector):
    """Collector for akshdeepsingh7/football-api league standings data."""

    def __init__(self, db_path: str = None):
        super().__init__('football_api', db_path)
        self.source_url = f"{self.repo_config.url}/standings.json"
        self.sport_id = 2  # Soccer
        
        # League mapping to standardize names
        self.league_mapping = {
            "Premier League": "Premier League",
            "La Liga": "La Liga",
            "Bundesliga": "Bundesliga", 
            "Serie A": "Serie A",
            "Ligue 1": "Ligue 1",
            "Champions League": "UEFA Champions League",
            "Championship": "Championship",
            "Major League Soccer (MLS)": "MLS",
            "Indian Super League": "Indian Super League",
            "Liga Profesional Argentina (Clausura)": "Liga Profesional Argentina",
            "Brasileirão": "Brasileirão"
        }
        
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """Define expected data schemas for validation."""
        return {
            'fixtures': {
                'sport_id': int,
                'league_id': int,
                'home_team_id': int,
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
        """Collect league standings data from the repository."""
        try:
            self.logger.info(f"Fetching data from {self.source_url}")
            
            response = requests.get(self.source_url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract last updated timestamp
            last_updated = data.get('last_updated', {})
            utc_timestamp = last_updated.get('UTC', '')
            
            self.logger.info(f"Data last updated: {utc_timestamp}")
            
            # Process standings for each league
            standings_data = data.get('standings', {})
            all_fixtures = []
            
            for league_name, teams in standings_data.items():
                if league_name not in self.league_mapping:
                    self.logger.warning(f"Unknown league: {league_name}")
                    continue
                    
                standardized_league = self.league_mapping[league_name]
                self.logger.info(f"Processing {standardized_league} with {len(teams)} teams")
                
                # Create league entry if needed
                league_id = self._get_or_create_league(standardized_league)
                
                # Process each team in the standings
                for team_data in teams:
                    team_name = team_data.get('Team', '').strip()
                    if not team_name:
                        continue
                        
                    # Create team entry if needed
                    team_id = self._get_or_create_team(team_name, league_id)
                    
                    # Create a standings "fixture" to store team performance data
                    fixture_data = {
                        'sport_id': self.sport_id,
                        'league_id': league_id,
                        'home_team_id': team_id,
                        'away_team_id': None,
                        'player1_name': None,
                        'player2_name': None,
                        'event_name': f"{standardized_league} Standings",
                        'start_time': self._parse_timestamp(utc_timestamp),
                        'status': 'completed',
                        'home_score': None,
                        'away_score': None,
                        'result': None,
                        'metadata': json.dumps({
                            'type': 'league_standings',
                            'position': int(team_data.get('Position', 0)),
                            'played': int(team_data.get('Played', 0)),
                            'wins': int(team_data.get('Wins', 0)),
                            'draws': int(team_data.get('Draws', 0)),
                            'losses': int(team_data.get('Losses', 0)),
                            'goal_difference': int(team_data.get('Goal Difference', 0)),
                            'points': int(team_data.get('Points', 0)),
                            'source': 'akshdeepsingh7/football-api',
                            'license': 'Public Domain',
                            'last_updated': utc_timestamp
                        })
                    }
                    
                    all_fixtures.append(fixture_data)
            
            self.logger.info(f"Collected {len(all_fixtures)} team standings records")

            return {
                'success': True,
                'records_collected': len(all_fixtures),
                'data': all_fixtures,
                'source': 'akshdeepsingh7/football-api',
                'attribution': self.repo_config.attribution
            }
            
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch data: {e}")
            return {'success': False, 'error': str(e), 'records_collected': 0}
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {e}")
            return {'success': False, 'error': str(e), 'records_collected': 0}
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            return {'success': False, 'error': str(e), 'records_collected': 0}
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp from the API format."""
        try:
            if not timestamp_str:
                return datetime.now(timezone.utc)
                
            # Format: "Sunday, 19 October 2025, 07:37 PM UTC"
            # Remove day name and parse
            parts = timestamp_str.split(', ', 1)
            if len(parts) > 1:
                date_part = parts[1].replace(' UTC', '')
                # Try to parse the date
                try:
                    dt = datetime.strptime(date_part, "%d %B %Y, %I:%M %p")
                    return dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    pass
            
            # Fallback to current time
            return datetime.now(timezone.utc)
            
        except Exception as e:
            self.logger.warning(f"Failed to parse timestamp '{timestamp_str}': {e}")
            return datetime.now(timezone.utc)
    
    def _get_or_create_league(self, league_name: str) -> int:
        """Get or create league ID for the given league name."""
        # Check if league exists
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
            (league_name, self.sport_id, self._get_league_country(league_name), datetime.now(timezone.utc))
        )
        db.connection.commit()
        return cursor.lastrowid
    
    def _get_or_create_team(self, team_name: str, league_id: int) -> int:
        """Get or create team ID for the given team name."""
        # Check if team exists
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
            (team_name, self.sport_id, league_id, self._get_team_country(team_name), datetime.now(timezone.utc))
        )
        db.connection.commit()
        return cursor.lastrowid
    
    def _get_league_country(self, league_name: str) -> str:
        """Get country for league based on name."""
        country_mapping = {
            "Premier League": "England",
            "La Liga": "Spain", 
            "Bundesliga": "Germany",
            "Serie A": "Italy",
            "Ligue 1": "France",
            "UEFA Champions League": "Europe",
            "Championship": "England",
            "MLS": "USA",
            "Indian Super League": "India",
            "Liga Profesional Argentina": "Argentina",
            "Brasileirão": "Brazil"
        }
        return country_mapping.get(league_name, "Unknown")
    
    def _get_team_country(self, team_name: str) -> str:
        """Get country for team based on name patterns."""
        # Simple heuristics based on team names
        if any(word in team_name.lower() for word in ['fc', 'united', 'city', 'town', 'rovers', 'albion']):
            return "England"
        elif any(word in team_name.lower() for word in ['real', 'atletico', 'barcelona', 'valencia']):
            return "Spain"
        elif any(word in team_name.lower() for word in ['bayern', 'borussia', 'bayer', 'werder']):
            return "Germany"
        elif any(word in team_name.lower() for word in ['inter', 'milan', 'juventus', 'roma', 'napoli']):
            return "Italy"
        elif any(word in team_name.lower() for word in ['psg', 'marseille', 'lyon', 'lille']):
            return "France"
        else:
            return "Unknown"
    
    def get_attribution_info(self) -> Dict[str, str]:
        """Return attribution information for this data source."""
        return {
            'source': 'akshdeepsingh7/football-api',
            'license': 'Public Domain',
            'url': 'https://github.com/akshdeepsingh7/football-api',
            'description': 'Automated Football League Standings Tracker'
        }
