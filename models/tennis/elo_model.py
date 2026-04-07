"""
Elo rating system for tennis match prediction.
Implements surface-specific Elo ratings with recent form weighting
and fatigue adjustments.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import math

from models.base_model import BaseModel

logger = logging.getLogger(__name__)


class TennisEloModel(BaseModel):
    """Elo rating system for tennis predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Tennis Elo model."""
        super().__init__(config, 'tennis')
        
        # Elo parameters
        self.base_rating = 1500  # Starting rating for new players
        self.k_factor = 32  # K-factor for rating updates
        self.surface_k_factors = {
            'hard': 32,
            'clay': 28,
            'grass': 36,
            'carpet': 30
        }
        
        # Player ratings by surface
        self.player_ratings = {}  # {player_id: {surface: rating}}
        
        # Surface adjustments
        self.surface_advantages = {}  # {player_id: {surface: advantage}}
        
        # Recent form tracking
        self.recent_form_window = 10  # Number of recent matches to consider
        self.form_weight = 0.2  # Weight of recent form in prediction
        
        # Fatigue modeling
        self.fatigue_decay_days = 7  # Days for fatigue to decay
        self.max_fatigue_penalty = 50  # Maximum rating penalty for fatigue
        
        logger.info("Tennis Elo model initialized")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train the Elo model on historical match data.
        
        Args:
            training_data: DataFrame with columns: player1_id, player2_id, 
                          winner_id, surface, match_date, sets_played
        """
        logger.info(f"Training Tennis Elo model on {len(training_data)} matches")
        
        # Prepare data
        matches = self._prepare_training_data(training_data)
        
        # Initialize player ratings
        self._initialize_player_ratings(matches)
        
        # Process matches chronologically to update ratings
        for _, match in matches.iterrows():
            self._process_match_for_training(match)
        
        # Calculate surface advantages
        self._calculate_surface_advantages(matches)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Tennis Elo model training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Predict match outcome probabilities.
        
        Args:
            fixture_data: Dictionary with player1_id, player2_id, surface
            
        Returns:
            Dictionary with probabilities for player1, player2
        """
        if not self.is_trained:
            logger.warning("Model not trained, returning uniform probabilities")
            return {'player1': 0.5, 'player2': 0.5}
        
        player1_id = fixture_data.get('player1_id')
        player2_id = fixture_data.get('player2_id')
        surface = fixture_data.get('surface', 'hard').lower()
        match_date = fixture_data.get('match_date', datetime.now())
        
        if not player1_id or not player2_id:
            logger.error("Missing player IDs in fixture data")
            return {'player1': 0.5, 'player2': 0.5}
        
        # Get current ratings
        player1_rating = self._get_current_rating(player1_id, surface, match_date)
        player2_rating = self._get_current_rating(player2_id, surface, match_date)
        
        # Apply recent form adjustments
        player1_form = self._get_recent_form_adjustment(player1_id, match_date)
        player2_form = self._get_recent_form_adjustment(player2_id, match_date)
        
        # Apply fatigue adjustments
        player1_fatigue = self._get_fatigue_adjustment(player1_id, match_date)
        player2_fatigue = self._get_fatigue_adjustment(player2_id, match_date)
        
        # Adjusted ratings
        adjusted_rating1 = player1_rating + player1_form + player1_fatigue
        adjusted_rating2 = player2_rating + player2_form + player2_fatigue
        
        # Calculate win probability using Elo formula
        rating_diff = adjusted_rating1 - adjusted_rating2
        player1_prob = 1 / (1 + 10 ** (-rating_diff / 400))
        player2_prob = 1 - player1_prob
        
        probabilities = {'player1': player1_prob, 'player2': player2_prob}
        
        # Validate and normalize
        probabilities = self.normalize_probabilities(probabilities)
        
        if not self.validate_prediction(probabilities):
            logger.warning("Invalid prediction, returning uniform probabilities")
            return {'player1': 0.5, 'player2': 0.5}
        
        return probabilities
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update player ratings based on match result.
        
        Args:
            match_result: Dictionary with player1_id, player2_id, winner_id,
                         surface, match_date, sets_played
        """
        player1_id = match_result.get('player1_id')
        player2_id = match_result.get('player2_id')
        winner_id = match_result.get('winner_id')
        surface = match_result.get('surface', 'hard').lower()
        match_date = match_result.get('match_date', datetime.now())
        sets_played = match_result.get('sets_played', 3)
        
        if None in [player1_id, player2_id, winner_id]:
            logger.error("Missing data in match result")
            return
        
        # Initialize ratings if players are new
        self._ensure_player_exists(player1_id)
        self._ensure_player_exists(player2_id)
        
        # Get current ratings
        rating1 = self._get_current_rating(player1_id, surface, match_date)
        rating2 = self._get_current_rating(player2_id, surface, match_date)
        
        # Calculate expected scores
        expected1 = 1 / (1 + 10 ** ((rating2 - rating1) / 400))
        expected2 = 1 - expected1
        
        # Actual scores
        actual1 = 1.0 if winner_id == player1_id else 0.0
        actual2 = 1.0 if winner_id == player2_id else 0.0
        
        # Get K-factor for this surface
        k_factor = self.surface_k_factors.get(surface, self.k_factor)
        
        # Adjust K-factor based on match importance (more sets = more important)
        k_adjustment = min(1.5, sets_played / 3)
        adjusted_k = k_factor * k_adjustment
        
        # Update ratings
        new_rating1 = rating1 + adjusted_k * (actual1 - expected1)
        new_rating2 = rating2 + adjusted_k * (actual2 - expected2)
        
        # Store updated ratings
        self.player_ratings[player1_id][surface] = new_rating1
        self.player_ratings[player2_id][surface] = new_rating2
        
        # Update match history for form tracking
        self._update_match_history(player1_id, match_result, actual1)
        self._update_match_history(player2_id, match_result, actual2)
        
        logger.debug(f"Updated ratings: {player1_id} {rating1:.0f}->{new_rating1:.0f}, "
                    f"{player2_id} {rating2:.0f}->{new_rating2:.0f}")
    
    def _prepare_training_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare training data for processing."""
        required_cols = ['player1_id', 'player2_id', 'winner_id', 'surface', 'match_date']
        for col in required_cols:
            if col not in data.columns:
                raise ValueError(f"Missing required column: {col}")
        
        # Convert match_date to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(data['match_date']):
            data['match_date'] = pd.to_datetime(data['match_date'])
        
        # Normalize surface names
        data['surface'] = data['surface'].str.lower()
        
        # Sort by date
        data = data.sort_values('match_date').copy()
        
        # Add sets_played if not present
        if 'sets_played' not in data.columns:
            data['sets_played'] = 3  # Default to 3 sets
        
        return data
    
    def _initialize_player_ratings(self, matches: pd.DataFrame) -> None:
        """Initialize player ratings to base rating for all surfaces."""
        players = set(matches['player1_id'].unique()) | set(matches['player2_id'].unique())
        surfaces = matches['surface'].unique()
        
        for player in players:
            self.player_ratings[player] = {}
            for surface in surfaces:
                self.player_ratings[player][surface] = self.base_rating
            
            # Initialize match history
            self.player_ratings[player]['match_history'] = []
        
        logger.info(f"Initialized ratings for {len(players)} players on {len(surfaces)} surfaces")
    
    def _process_match_for_training(self, match: pd.Series) -> None:
        """Process a single match during training."""
        match_dict = match.to_dict()
        self.update_ratings(match_dict)
    
    def _calculate_surface_advantages(self, matches: pd.DataFrame) -> None:
        """Calculate surface-specific advantages for players."""
        for player_id in self.player_ratings.keys():
            if player_id == 'match_history':
                continue
                
            self.surface_advantages[player_id] = {}
            
            # Calculate relative performance on each surface
            player_matches = matches[
                (matches['player1_id'] == player_id) | 
                (matches['player2_id'] == player_id)
            ]
            
            for surface in matches['surface'].unique():
                surface_matches = player_matches[player_matches['surface'] == surface]
                
                if len(surface_matches) < 5:  # Need minimum matches
                    self.surface_advantages[player_id][surface] = 0.0
                    continue
                
                # Calculate win rate on this surface
                wins = len(surface_matches[surface_matches['winner_id'] == player_id])
                win_rate = wins / len(surface_matches)
                
                # Calculate overall win rate
                total_wins = len(player_matches[player_matches['winner_id'] == player_id])
                overall_win_rate = total_wins / len(player_matches)
                
                # Surface advantage is difference from overall performance
                advantage = (win_rate - overall_win_rate) * 100  # Convert to rating points
                self.surface_advantages[player_id][surface] = advantage
    
    def _get_current_rating(self, player_id: str, surface: str, match_date: datetime) -> float:
        """Get current rating for player on specific surface."""
        if player_id not in self.player_ratings:
            return self.base_rating
        
        base_rating = self.player_ratings[player_id].get(surface, self.base_rating)
        surface_advantage = self.surface_advantages.get(player_id, {}).get(surface, 0.0)
        
        return base_rating + surface_advantage
    
    def _get_recent_form_adjustment(self, player_id: str, match_date: datetime) -> float:
        """Calculate recent form adjustment for player."""
        if player_id not in self.player_ratings:
            return 0.0
        
        match_history = self.player_ratings[player_id].get('match_history', [])
        
        # Get recent matches (within form window and before current match)
        recent_matches = [
            match for match in match_history
            if match['date'] < match_date and 
               (match_date - match['date']).days <= 30  # Within last 30 days
        ]
        
        if len(recent_matches) < 3:
            return 0.0
        
        # Take most recent matches up to window size
        recent_matches = sorted(recent_matches, key=lambda x: x['date'], reverse=True)
        recent_matches = recent_matches[:self.recent_form_window]
        
        # Calculate form score (weighted by recency)
        form_score = 0.0
        total_weight = 0.0
        
        for i, match in enumerate(recent_matches):
            weight = 1.0 / (i + 1)  # More recent matches have higher weight
            result_score = match['result']  # 1.0 for win, 0.0 for loss
            form_score += weight * result_score
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        avg_form = form_score / total_weight
        
        # Convert to rating adjustment (-50 to +50 points)
        form_adjustment = (avg_form - 0.5) * 100 * self.form_weight
        
        return form_adjustment
    
    def _get_fatigue_adjustment(self, player_id: str, match_date: datetime) -> float:
        """Calculate fatigue adjustment based on recent match frequency."""
        if player_id not in self.player_ratings:
            return 0.0
        
        match_history = self.player_ratings[player_id].get('match_history', [])
        
        # Count matches in last 7 days
        recent_matches = [
            match for match in match_history
            if match['date'] < match_date and 
               (match_date - match['date']).days <= 7
        ]
        
        if len(recent_matches) <= 1:
            return 0.0  # No fatigue if 1 or fewer matches
        
        # Calculate fatigue penalty
        matches_per_week = len(recent_matches)
        fatigue_penalty = min(self.max_fatigue_penalty, 
                            (matches_per_week - 1) * 15)  # 15 points per extra match
        
        return -fatigue_penalty
    
    def _update_match_history(self, player_id: str, match_result: Dict[str, Any], 
                            result_score: float) -> None:
        """Update player's match history for form tracking."""
        if 'match_history' not in self.player_ratings[player_id]:
            self.player_ratings[player_id]['match_history'] = []
        
        match_record = {
            'date': match_result['match_date'],
            'opponent': (match_result['player2_id'] if match_result['player1_id'] == player_id 
                        else match_result['player1_id']),
            'surface': match_result['surface'],
            'result': result_score
        }
        
        self.player_ratings[player_id]['match_history'].append(match_record)
        
        # Keep only recent history (last 50 matches)
        if len(self.player_ratings[player_id]['match_history']) > 50:
            self.player_ratings[player_id]['match_history'] = \
                self.player_ratings[player_id]['match_history'][-50:]
    
    def _ensure_player_exists(self, player_id: str) -> None:
        """Ensure player exists in ratings dictionary."""
        if player_id not in self.player_ratings:
            self.player_ratings[player_id] = {
                'hard': self.base_rating,
                'clay': self.base_rating,
                'grass': self.base_rating,
                'carpet': self.base_rating,
                'match_history': []
            }
            
            self.surface_advantages[player_id] = {
                'hard': 0.0,
                'clay': 0.0,
                'grass': 0.0,
                'carpet': 0.0
            }
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get model state for saving."""
        return {
            'base_rating': self.base_rating,
            'k_factor': self.k_factor,
            'surface_k_factors': self.surface_k_factors,
            'player_ratings': self.player_ratings,
            'surface_advantages': self.surface_advantages
        }
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set model state from loading."""
        self.base_rating = state.get('base_rating', 1500)
        self.k_factor = state.get('k_factor', 32)
        self.surface_k_factors = state.get('surface_k_factors', {})
        self.player_ratings = state.get('player_ratings', {})
        self.surface_advantages = state.get('surface_advantages', {})
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for Tennis Elo model."""
        return {
            'elo_rating_difference': 0.6,
            'surface_advantage': 0.2,
            'recent_form': 0.15,
            'fatigue_factor': 0.05
        }
    
    def get_player_rating(self, player_id: str, surface: str = 'hard') -> float:
        """Get current rating for a player on specific surface."""
        return self._get_current_rating(player_id, surface, datetime.now())
