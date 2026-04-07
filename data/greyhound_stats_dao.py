#!/usr/bin/env python3
"""
Data Access Object for greyhound statistics.
Handles all database operations for scraped greyhound data.
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import json

logger = logging.getLogger(__name__)

class GreyhoundStatsDAO:
    """Data Access Object for greyhound statistics."""
    
    def __init__(self, db_connection):
        """Initialize with database connection."""
        self.connection = db_connection
    
    def store_greyhound_stats(self, team_id: int, stats: Dict[str, Any]) -> bool:
        """
        Store complete greyhound statistics in the database.
        
        Args:
            team_id: ID of the greyhound team
            stats: Dictionary containing scraped statistics
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Start transaction
            cursor = self.connection.cursor()
            
            # 1. Store summary statistics
            self._store_summary_stats(cursor, team_id, stats)
            
            # 2. Store speed ratings
            if 'speed_ratings' in stats and stats['speed_ratings']:
                self._store_speed_ratings(cursor, team_id, stats['speed_ratings'])
            
            # 3. Store weight data
            if 'weight_data' in stats and stats['weight_data']:
                self._store_weight_data(cursor, team_id, stats['weight_data'])
            
            # 4. Store going performance
            if 'going_performance' in stats and stats['going_performance']:
                self._store_going_performance(cursor, team_id, stats['going_performance'])
            
            # 5. Store distance performance
            if 'distance_performance' in stats and stats['distance_performance']:
                self._store_distance_performance(cursor, team_id, stats['distance_performance'])
            
            # 6. Store recent form
            if 'recent_form' in stats and stats['recent_form']:
                self._store_recent_form(cursor, team_id, stats['recent_form'])
            
            # 7. Calculate and store data quality
            quality_score = self._calculate_data_quality(stats)
            self._store_data_quality(cursor, team_id, True, None, quality_score)
            
            # Commit transaction
            self.connection.commit()
            
            logger.info(f"Successfully stored greyhound stats for team_id {team_id}")
            return True
            
        except Exception as e:
            # Rollback transaction
            self.connection.rollback()
            logger.error(f"Error storing greyhound stats for team_id {team_id}: {e}")
            
            # Store error in data quality table
            try:
                self._store_data_quality(cursor, team_id, False, str(e), 0.0)
                self.connection.commit()
            except:
                pass
            
            return False
    
    def _store_summary_stats(self, cursor, team_id: int, stats: Dict[str, Any]):
        """Store summary statistics."""
        career_stats = stats.get('career_stats', {})
        
        cursor.execute("""
            INSERT OR REPLACE INTO greyhound_stats 
            (team_id, scraped_at, profile_url, total_runs, total_wins, total_places, 
             win_rate, place_rate, total_earnings, data_quality_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            team_id,
            datetime.now(),
            stats.get('profile_url', ''),
            career_stats.get('total_runs', 0),
            career_stats.get('total_wins', 0),
            career_stats.get('total_places', 0),
            career_stats.get('win_rate', 0.0),
            career_stats.get('place_rate', 0.0),
            career_stats.get('total_earnings', 0),
            self._calculate_data_quality(stats)
        ))
    
    def _store_speed_ratings(self, cursor, team_id: int, speed_ratings: Dict[str, float]):
        """Store speed ratings by distance."""
        # Clear existing speed ratings
        cursor.execute("DELETE FROM greyhound_speed_ratings WHERE team_id = ?", (team_id,))
        
        for distance_str, rating in speed_ratings.items():
            try:
                # Extract numeric distance
                distance = int(float(distance_str))
                if distance > 0 and 0 <= rating <= 100:  # Validate reasonable values
                    cursor.execute("""
                        INSERT INTO greyhound_speed_ratings 
                        (team_id, distance_meters, speed_rating)
                        VALUES (?, ?, ?)
                    """, (team_id, distance, rating))
            except (ValueError, TypeError):
                logger.warning(f"Invalid speed rating data: {distance_str}={rating}")
    
    def _store_weight_data(self, cursor, team_id: int, weight_data: Dict[str, Any]):
        """Store weight data."""
        cursor.execute("""
            INSERT OR REPLACE INTO greyhound_weight_data 
            (team_id, current_weight, average_weight, min_weight, max_weight)
            VALUES (?, ?, ?, ?, ?)
        """, (
            team_id,
            weight_data.get('current_weight'),
            weight_data.get('avg_weight'),
            weight_data.get('weight_range', {}).get('min'),
            weight_data.get('weight_range', {}).get('max')
        ))
    
    def _store_going_performance(self, cursor, team_id: int, going_performance: Dict[str, Dict]):
        """Store going (track condition) performance."""
        # Clear existing going performance
        cursor.execute("DELETE FROM greyhound_going_performance WHERE team_id = ?", (team_id,))
        
        for going, performance in going_performance.items():
            cursor.execute("""
                INSERT INTO greyhound_going_performance 
                (team_id, going_condition, wins, places, runs, win_rate, place_rate)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                team_id,
                going,
                performance.get('wins', 0),
                performance.get('places', 0),
                performance.get('runs', 0),
                performance.get('win_rate', 0.0),
                performance.get('place_rate', 0.0)
            ))
    
    def _store_distance_performance(self, cursor, team_id: int, distance_performance: Dict[str, Dict]):
        """Store distance performance."""
        # Clear existing distance performance
        cursor.execute("DELETE FROM greyhound_distance_performance WHERE team_id = ?", (team_id,))
        
        for distance_str, performance in distance_performance.items():
            try:
                distance = int(float(distance_str))
                cursor.execute("""
                    INSERT INTO greyhound_distance_performance 
                    (team_id, distance_meters, wins, places, runs, win_rate, place_rate)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    team_id,
                    distance,
                    performance.get('wins', 0),
                    performance.get('places', 0),
                    performance.get('runs', 0),
                    performance.get('win_rate', 0.0),
                    performance.get('place_rate', 0.0)
                ))
            except (ValueError, TypeError):
                logger.warning(f"Invalid distance performance data: {distance_str}")
    
    def _store_recent_form(self, cursor, team_id: int, recent_form: List[Dict]):
        """Store recent form data."""
        # Clear existing recent form
        cursor.execute("DELETE FROM greyhound_recent_form WHERE team_id = ?", (team_id,))
        
        for race in recent_form:
            cursor.execute("""
                INSERT INTO greyhound_recent_form 
                (team_id, race_date, track_name, trap_number, grade, distance_meters,
                 starting_price, finish_position, sectional_time, actual_time,
                 going_condition, calculated_time, rating, trainer)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                team_id,
                race.get('date', ''),
                race.get('track', ''),
                race.get('trap', ''),
                race.get('grade', ''),
                race.get('distance', ''),
                race.get('sp', ''),
                race.get('position', ''),
                race.get('sectional', ''),
                race.get('time', ''),
                race.get('going', ''),
                race.get('calc_time', ''),
                race.get('rating', ''),
                race.get('trainer', '')
            ))
    
    def _store_data_quality(self, cursor, team_id: int, success: bool, error_message: Optional[str], quality_score: float):
        """Store data quality tracking information."""
        cursor.execute("""
            INSERT INTO greyhound_data_quality 
            (team_id, success, error_message, quality_score)
            VALUES (?, ?, ?, ?)
        """, (team_id, success, error_message, quality_score))
    
    def _calculate_data_quality(self, stats: Dict[str, Any]) -> float:
        """Calculate data quality score based on available sections."""
        sections = [
            'speed_ratings', 'weight_data', 'going_performance',
            'distance_performance', 'recent_form', 'career_stats'
        ]
        
        available_sections = 0
        for section in sections:
            if section in stats and stats[section]:
                available_sections += 1
        
        return (available_sections / len(sections)) * 100.0
    
    def get_greyhound_stats(self, team_id: int) -> Optional[Dict[str, Any]]:
        """Get complete greyhound statistics for a team."""
        try:
            # Get summary stats
            cursor = self.connection.execute("""
                SELECT * FROM greyhound_stats WHERE team_id = ?
            """, (team_id,))
            
            summary = cursor.fetchone()
            if not summary:
                return None
            
            # Convert to dict
            columns = [description[0] for description in cursor.description]
            stats = dict(zip(columns, summary))
            
            # Get speed ratings
            cursor = self.connection.execute("""
                SELECT distance_meters, speed_rating 
                FROM greyhound_speed_ratings WHERE team_id = ?
            """, (team_id,))
            stats['speed_ratings'] = {str(row[0]): row[1] for row in cursor.fetchall()}
            
            # Get weight data
            cursor = self.connection.execute("""
                SELECT * FROM greyhound_weight_data WHERE team_id = ?
            """, (team_id,))
            weight_row = cursor.fetchone()
            if weight_row:
                weight_columns = [description[0] for description in cursor.description]
                stats['weight_data'] = dict(zip(weight_columns, weight_row))
            
            # Get going performance
            cursor = self.connection.execute("""
                SELECT going_condition, wins, places, runs, win_rate, place_rate
                FROM greyhound_going_performance WHERE team_id = ?
            """, (team_id,))
            stats['going_performance'] = {
                row[0]: {
                    'wins': row[1], 'places': row[2], 'runs': row[3],
                    'win_rate': row[4], 'place_rate': row[5]
                } for row in cursor.fetchall()
            }
            
            # Get distance performance
            cursor = self.connection.execute("""
                SELECT distance_meters, wins, places, runs, win_rate, place_rate
                FROM greyhound_distance_performance WHERE team_id = ?
            """, (team_id,))
            stats['distance_performance'] = {
                str(row[0]): {
                    'wins': row[1], 'places': row[2], 'runs': row[3],
                    'win_rate': row[4], 'place_rate': row[5]
                } for row in cursor.fetchall()
            }
            
            # Get recent form
            cursor = self.connection.execute("""
                SELECT race_date, track_name, trap_number, grade, distance_meters,
                       starting_price, finish_position, sectional_time, actual_time,
                       going_condition, calculated_time, rating, trainer
                FROM greyhound_recent_form WHERE team_id = ?
                ORDER BY race_date DESC LIMIT 10
            """, (team_id,))
            
            stats['recent_form'] = [
                {
                    'date': row[0], 'track': row[1], 'trap': row[2], 'grade': row[3],
                    'distance': row[4], 'sp': row[5], 'position': row[6],
                    'sectional': row[7], 'time': row[8], 'going': row[9],
                    'calc_time': row[10], 'rating': row[11], 'trainer': row[12]
                } for row in cursor.fetchall()
            ]
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting greyhound stats for team_id {team_id}: {e}")
            return None
    
    def is_data_stale(self, team_id: int, max_age_hours: int = 24) -> bool:
        """Check if greyhound data is stale (older than max_age_hours)."""
        try:
            cursor = self.connection.execute("""
                SELECT last_updated FROM greyhound_stats 
                WHERE team_id = ?
            """, (team_id,))
            
            result = cursor.fetchone()
            if not result:
                return True  # No data exists, consider stale
            
            last_updated = datetime.fromisoformat(result[0])
            age = datetime.now() - last_updated
            
            return age > timedelta(hours=max_age_hours)
            
        except Exception as e:
            logger.error(f"Error checking data staleness for team_id {team_id}: {e}")
            return True  # Assume stale on error
    
    def get_teams_needing_update(self, max_age_hours: int = 24) -> List[Tuple[int, str]]:
        """Get list of greyhound teams that need data updates."""
        try:
            cursor = self.connection.execute("""
                SELECT t.id, t.name
                FROM teams t
                JOIN sports s ON t.sport_id = s.id
                LEFT JOIN greyhound_stats gs ON t.id = gs.team_id
                WHERE s.name = 'greyhound'
                AND (gs.last_updated IS NULL 
                     OR gs.last_updated < datetime('now', '-{} hours'))
                ORDER BY t.name
            """.format(max_age_hours))
            
            return cursor.fetchall()
            
        except Exception as e:
            logger.error(f"Error getting teams needing update: {e}")
            return []
