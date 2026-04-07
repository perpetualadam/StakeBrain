"""
Elo rating system for American football match prediction.
Implements team-based Elo ratings with home field advantage,
recent form weighting, and season adjustments.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import math

from models.base_model import BaseModel

logger = logging.getLogger(__name__)


class AmericanFootballEloModel(BaseModel):
    """Elo rating system for American football predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize American Football Elo model.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config, 'american_football')
        
        # Model parameters
        self.k_factor = 20  # Lower K-factor for NFL (fewer games, more stable)
        self.initial_rating = 1500  # Starting rating for new teams
        self.home_advantage = 65  # Home field advantage in Elo points
        self.season_regression = 0.75  # Regression to mean between seasons
        
        # Team ratings and history
        self.team_ratings = {}  # team_id -> current_rating
        self.rating_history = {}  # team_id -> [(date, rating), ...]
        self.team_names = {}  # team_id -> team_name
        
        # Performance tracking
        self.match_predictions = []
        
        logger.info("Initialized American Football Elo Model")
    
    def get_team_rating(self, team_id: int, team_name: str = None) -> float:
        """Get current rating for team, initialize if new."""
        if team_id not in self.team_ratings:
            self.team_ratings[team_id] = self.initial_rating
            self.rating_history[team_id] = []
            if team_name:
                self.team_names[team_id] = team_name
        return self.team_ratings[team_id]
    
    def calculate_expected_score(self, rating_home: float, rating_away: float) -> float:
        """Calculate expected score for home team vs away team."""
        # Add home field advantage
        adjusted_home_rating = rating_home + self.home_advantage
        rating_diff = rating_away - adjusted_home_rating
        expected = 1 / (1 + 10 ** (rating_diff / 400))
        return expected
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train the Elo model on historical match data.
        
        Args:
            training_data: DataFrame with columns: home_team_id, away_team_id,
                          home_score, away_score, match_date, result
        """
        logger.info(f"Training American Football Elo model on {len(training_data)} matches")
        
        # Prepare data
        matches = self._prepare_training_data(training_data)
        
        # Initialize team ratings
        self._initialize_team_ratings(matches)
        
        # Process matches chronologically to update ratings
        for _, match in matches.iterrows():
            self._process_match_for_training(match)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info(f"American Football Elo model training completed. {len(self.team_ratings)} teams rated.")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Predict match outcome probabilities.
        
        Args:
            fixture_data: Dictionary with home_team_id, away_team_id
            
        Returns:
            Dictionary with probabilities for home, away
        """
        if not self.is_trained:
            logger.warning("Model not trained, returning uniform probabilities")
            return {'home': 0.50, 'away': 0.50}
        
        home_team_id = fixture_data.get('home_team_id')
        away_team_id = fixture_data.get('away_team_id')
        
        if not home_team_id or not away_team_id:
            logger.error("Missing team IDs in fixture data")
            return {'home': 0.50, 'away': 0.50}
        
        # Get team ratings
        home_rating = self.get_team_rating(home_team_id)
        away_rating = self.get_team_rating(away_team_id)
        
        # Calculate expected score (probability of home win)
        home_prob = self.calculate_expected_score(home_rating, away_rating)
        away_prob = 1 - home_prob
        
        prediction = {
            'home': home_prob,
            'away': away_prob
        }
        
        logger.debug(f"Prediction: Home({home_team_id})={home_prob:.3f}, Away({away_team_id})={away_prob:.3f}")
        
        return prediction
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update team ratings based on match result.
        
        Args:
            match_result: Dictionary with home_team_id, away_team_id, result, match_date
        """
        home_team_id = match_result.get('home_team_id')
        away_team_id = match_result.get('away_team_id')
        result = match_result.get('result')
        match_date = match_result.get('match_date')
        
        if not all([home_team_id, away_team_id, result]):
            logger.error("Missing required fields in match result")
            return
        
        # Get current ratings
        home_rating = self.get_team_rating(home_team_id)
        away_rating = self.get_team_rating(away_team_id)
        
        # Calculate expected score
        expected_home = self.calculate_expected_score(home_rating, away_rating)
        
        # Determine actual score
        if result == 'home_win':
            actual_home = 1.0
        elif result == 'away_win':
            actual_home = 0.0
        else:
            logger.warning(f"Unknown result: {result}")
            return
        
        # Calculate margin of victory adjustment (NFL specific)
        home_score = match_result.get('home_score', 0)
        away_score = match_result.get('away_score', 0)
        margin = abs(home_score - away_score)
        
        # Adjust K-factor based on margin of victory
        adjusted_k = self.k_factor * (1 + margin / 25.0)  # Scale margin impact
        adjusted_k = min(adjusted_k, self.k_factor * 2)  # Cap at 2x base K-factor
        
        # Update ratings
        rating_change = adjusted_k * (actual_home - expected_home)
        
        new_home_rating = home_rating + rating_change
        new_away_rating = away_rating - rating_change
        
        # Store updated ratings
        self.team_ratings[home_team_id] = new_home_rating
        self.team_ratings[away_team_id] = new_away_rating
        
        # Record rating history
        if match_date:
            self.rating_history[home_team_id].append((match_date, new_home_rating))
            self.rating_history[away_team_id].append((match_date, new_away_rating))
        
        logger.debug(f"Rating update: Home {home_team_id}: {home_rating:.1f} -> {new_home_rating:.1f}")
        logger.debug(f"Rating update: Away {away_team_id}: {away_rating:.1f} -> {new_away_rating:.1f}")
    
    def _prepare_training_data(self, training_data: pd.DataFrame) -> pd.DataFrame:
        """Prepare and validate training data."""
        matches = training_data.copy()
        
        # Ensure required columns exist
        required_columns = ['home_team_id', 'away_team_id', 'result']
        missing_columns = [col for col in required_columns if col not in matches.columns]
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")
        
        # Convert match_date to datetime if it exists
        if 'match_date' in matches.columns:
            matches['match_date'] = pd.to_datetime(matches['match_date'])
            matches = matches.sort_values('match_date')
        elif 'start_time' in matches.columns:
            matches['match_date'] = pd.to_datetime(matches['start_time'])
            matches = matches.sort_values('match_date')
        
        # Filter out invalid results (exclude standings and other non-game results)
        valid_results = ['home_win', 'away_win']
        matches = matches[matches['result'].isin(valid_results)]
        
        logger.info(f"Prepared {len(matches)} valid matches for training")
        return matches
    
    def _initialize_team_ratings(self, matches: pd.DataFrame) -> None:
        """Initialize ratings for all teams in the dataset."""
        all_teams = set(matches['home_team_id'].dropna()) | set(matches['away_team_id'].dropna())
        
        for team_id in all_teams:
            if pd.notna(team_id):
                self.get_team_rating(int(team_id))
        
        logger.info(f"Initialized ratings for {len(all_teams)} teams")
    
    def _process_match_for_training(self, match: pd.Series) -> None:
        """Process a single match for training."""
        try:
            home_team_id = int(match['home_team_id']) if pd.notna(match['home_team_id']) else None
            away_team_id = int(match['away_team_id']) if pd.notna(match['away_team_id']) else None
            
            if not home_team_id or not away_team_id:
                return
            
            # Make prediction before updating ratings
            prediction = self.predict({
                'home_team_id': home_team_id,
                'away_team_id': away_team_id
            })
            
            # Store prediction for validation
            self.match_predictions.append({
                'home_team_id': home_team_id,
                'away_team_id': away_team_id,
                'predicted_home_prob': prediction['home'],
                'actual_result': match['result'],
                'correct': (prediction['home'] > 0.5 and match['result'] == 'home_win') or 
                          (prediction['home'] < 0.5 and match['result'] == 'away_win'),
                'match_date': match.get('match_date')
            })
            
            # Update ratings based on actual result
            self.update_ratings({
                'home_team_id': home_team_id,
                'away_team_id': away_team_id,
                'result': match['result'],
                'home_score': match.get('home_score', 0),
                'away_score': match.get('away_score', 0),
                'match_date': match.get('match_date')
            })
            
        except Exception as e:
            logger.error(f"Error processing match: {e}")
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get model state for saving."""
        return {
            'team_ratings': self.team_ratings,
            'rating_history': self.rating_history,
            'team_names': self.team_names,
            'k_factor': self.k_factor,
            'initial_rating': self.initial_rating,
            'home_advantage': self.home_advantage,
            'match_predictions': self.match_predictions
        }
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set model state from loaded data."""
        self.team_ratings = state.get('team_ratings', {})
        self.rating_history = state.get('rating_history', {})
        self.team_names = state.get('team_names', {})
        self.k_factor = state.get('k_factor', 20)
        self.initial_rating = state.get('initial_rating', 1500)
        self.home_advantage = state.get('home_advantage', 65)
        self.match_predictions = state.get('match_predictions', [])
    
    def get_team_strength_report(self) -> pd.DataFrame:
        """Generate team strength report."""
        if not self.team_ratings:
            return pd.DataFrame()
        
        teams_data = []
        for team_id, rating in self.team_ratings.items():
            teams_data.append({
                'team_id': team_id,
                'team_name': self.team_names.get(team_id, f'Team_{team_id}'),
                'rating': rating,
                'games_played': len(self.rating_history.get(team_id, []))
            })
        
        df = pd.DataFrame(teams_data)
        df = df.sort_values('rating', ascending=False)
        df['rank'] = range(1, len(df) + 1)
        
        return df[['rank', 'team_name', 'rating', 'games_played']]
