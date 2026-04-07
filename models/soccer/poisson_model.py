"""
Dixon-Coles Poisson model for soccer match prediction.
Implements the Dixon-Coles modification to the standard Poisson model
with time decay and home advantage.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from scipy.optimize import minimize
from scipy.stats import poisson
import math

from models.base_model import BaseModel

logger = logging.getLogger(__name__)


class DixonColesModel(BaseModel):
    """Dixon-Coles Poisson model for soccer predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Dixon-Coles model."""
        super().__init__(config, 'soccer')
        
        # Model parameters
        self.home_advantage = 0.3  # Home advantage parameter
        self.rho = 0.0  # Dixon-Coles correlation parameter
        self.xi = 0.001  # Time decay parameter (per day)
        
        # Team ratings (attack and defense)
        self.team_ratings = {}  # {team_id: {'attack': float, 'defense': float}}
        
        # Training parameters
        self.max_iterations = 1000
        self.convergence_tolerance = 1e-6
        
        logger.info("Dixon-Coles Poisson model initialized")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train the Dixon-Coles model on historical match data.
        
        Args:
            training_data: DataFrame with columns: home_team_id, away_team_id, 
                          home_goals, away_goals, match_date
        """
        logger.info(f"Training Dixon-Coles model on {len(training_data)} matches")
        
        # Prepare data
        matches = self._prepare_training_data(training_data)
        
        # Initialize team ratings
        self._initialize_team_ratings(matches)
        
        # Optimize parameters using maximum likelihood
        self._optimize_parameters(matches)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Dixon-Coles model training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Predict match outcome probabilities.
        
        Args:
            fixture_data: Dictionary with home_team_id, away_team_id
            
        Returns:
            Dictionary with probabilities for home, draw, away
        """
        if not self.is_trained:
            logger.warning("Model not trained, returning uniform probabilities")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        home_team_id = fixture_data.get('home_team_id')
        away_team_id = fixture_data.get('away_team_id')
        
        if not home_team_id or not away_team_id:
            logger.error("Missing team IDs in fixture data")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        # Get team ratings
        home_ratings = self.team_ratings.get(home_team_id, {'attack': 1.0, 'defense': 1.0})
        away_ratings = self.team_ratings.get(away_team_id, {'attack': 1.0, 'defense': 1.0})
        
        # Calculate expected goals
        home_expected = self._calculate_expected_goals(
            home_ratings['attack'], away_ratings['defense'], True
        )
        away_expected = self._calculate_expected_goals(
            away_ratings['attack'], home_ratings['defense'], False
        )
        
        # Calculate match outcome probabilities
        probabilities = self._calculate_match_probabilities(home_expected, away_expected)
        
        # Validate and normalize
        probabilities = self.normalize_probabilities(probabilities)
        
        if not self.validate_prediction(probabilities):
            logger.warning("Invalid prediction, returning uniform probabilities")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        return probabilities
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update team ratings based on match result.
        
        Args:
            match_result: Dictionary with home_team_id, away_team_id, 
                         home_goals, away_goals, match_date
        """
        home_team_id = match_result.get('home_team_id')
        away_team_id = match_result.get('away_team_id')
        home_goals = match_result.get('home_goals')
        away_goals = match_result.get('away_goals')
        
        if None in [home_team_id, away_team_id, home_goals, away_goals]:
            logger.error("Missing data in match result")
            return
        
        # Initialize ratings if teams are new
        if home_team_id not in self.team_ratings:
            self.team_ratings[home_team_id] = {'attack': 1.0, 'defense': 1.0}
        if away_team_id not in self.team_ratings:
            self.team_ratings[away_team_id] = {'attack': 1.0, 'defense': 1.0}
        
        # Simple rating update (can be improved with more sophisticated methods)
        learning_rate = 0.1
        
        # Expected goals
        home_expected = self._calculate_expected_goals(
            self.team_ratings[home_team_id]['attack'],
            self.team_ratings[away_team_id]['defense'],
            True
        )
        away_expected = self._calculate_expected_goals(
            self.team_ratings[away_team_id]['attack'],
            self.team_ratings[home_team_id]['defense'],
            False
        )
        
        # Update ratings based on performance vs expectation
        home_attack_update = learning_rate * (home_goals - home_expected)
        home_defense_update = learning_rate * (away_expected - away_goals)
        away_attack_update = learning_rate * (away_goals - away_expected)
        away_defense_update = learning_rate * (home_expected - home_goals)
        
        self.team_ratings[home_team_id]['attack'] += home_attack_update
        self.team_ratings[home_team_id]['defense'] += home_defense_update
        self.team_ratings[away_team_id]['attack'] += away_attack_update
        self.team_ratings[away_team_id]['defense'] += away_defense_update
        
        # Ensure ratings stay positive
        for team_id in [home_team_id, away_team_id]:
            self.team_ratings[team_id]['attack'] = max(0.1, self.team_ratings[team_id]['attack'])
            self.team_ratings[team_id]['defense'] = max(0.1, self.team_ratings[team_id]['defense'])
    
    def _prepare_training_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare training data for optimization."""
        # Ensure required columns exist
        required_cols = ['home_team_id', 'away_team_id', 'home_goals', 'away_goals', 'match_date']
        for col in required_cols:
            if col not in data.columns:
                raise ValueError(f"Missing required column: {col}")
        
        # Convert match_date to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(data['match_date']):
            data['match_date'] = pd.to_datetime(data['match_date'])
        
        # Sort by date
        data = data.sort_values('match_date').copy()
        
        # Calculate days since most recent match for time decay
        max_date = data['match_date'].max()
        data['days_ago'] = (max_date - data['match_date']).dt.days
        
        return data
    
    def _initialize_team_ratings(self, matches: pd.DataFrame) -> None:
        """Initialize team ratings to neutral values."""
        teams = set(matches['home_team_id'].unique()) | set(matches['away_team_id'].unique())
        
        for team in teams:
            self.team_ratings[team] = {'attack': 1.0, 'defense': 1.0}
        
        logger.info(f"Initialized ratings for {len(teams)} teams")
    
    def _calculate_expected_goals(self, attack_rating: float, defense_rating: float, 
                                 is_home: bool) -> float:
        """
        Calculate expected goals using team ratings.
        
        Args:
            attack_rating: Attacking team's rating
            defense_rating: Defending team's rating
            is_home: Whether attacking team is at home
            
        Returns:
            Expected goals
        """
        home_factor = math.exp(self.home_advantage) if is_home else 1.0
        expected = attack_rating * defense_rating * home_factor
        return max(0.01, expected)  # Ensure positive
    
    def _calculate_match_probabilities(self, home_expected: float, 
                                     away_expected: float) -> Dict[str, float]:
        """
        Calculate match outcome probabilities using Poisson distribution.
        
        Args:
            home_expected: Expected home goals
            away_expected: Expected away goals
            
        Returns:
            Dictionary with home, draw, away probabilities
        """
        max_goals = 10  # Calculate up to 10 goals for each team
        
        home_prob = 0.0
        draw_prob = 0.0
        away_prob = 0.0
        
        for home_goals in range(max_goals + 1):
            for away_goals in range(max_goals + 1):
                # Basic Poisson probabilities
                home_poisson = poisson.pmf(home_goals, home_expected)
                away_poisson = poisson.pmf(away_goals, away_expected)
                
                # Apply Dixon-Coles correction for low-scoring games
                correction = self._dixon_coles_correction(home_goals, away_goals)
                
                prob = home_poisson * away_poisson * correction
                
                if home_goals > away_goals:
                    home_prob += prob
                elif home_goals == away_goals:
                    draw_prob += prob
                else:
                    away_prob += prob
        
        return {'home': home_prob, 'draw': draw_prob, 'away': away_prob}
    
    def _dixon_coles_correction(self, home_goals: int, away_goals: int) -> float:
        """
        Apply Dixon-Coles correction for low-scoring games.
        
        Args:
            home_goals: Home team goals
            away_goals: Away team goals
            
        Returns:
            Correction factor
        """
        if home_goals == 0 and away_goals == 0:
            return 1 - self.home_advantage * self.rho
        elif home_goals == 0 and away_goals == 1:
            return 1 + self.home_advantage * self.rho
        elif home_goals == 1 and away_goals == 0:
            return 1 + self.rho
        elif home_goals == 1 and away_goals == 1:
            return 1 - self.rho
        else:
            return 1.0
    
    def _optimize_parameters(self, matches: pd.DataFrame) -> None:
        """Optimize model parameters using maximum likelihood estimation."""
        logger.info("Optimizing Dixon-Coles parameters...")
        
        # Initial parameter values
        initial_params = [self.home_advantage, self.rho]
        
        # Add team attack and defense ratings
        teams = sorted(set(matches['home_team_id'].unique()) | 
                      set(matches['away_team_id'].unique()))
        
        for team in teams:
            initial_params.extend([
                self.team_ratings[team]['attack'],
                self.team_ratings[team]['defense']
            ])
        
        # Optimize
        try:
            result = minimize(
                self._negative_log_likelihood,
                initial_params,
                args=(matches, teams),
                method='L-BFGS-B',
                bounds=[(0.01, 1.0), (-0.5, 0.5)] + [(0.01, 5.0)] * (len(teams) * 2),
                options={'maxiter': self.max_iterations}
            )
            
            if result.success:
                self._update_parameters_from_optimization(result.x, teams)
                logger.info("Parameter optimization completed successfully")
            else:
                logger.warning("Parameter optimization did not converge")
                
        except Exception as e:
            logger.error(f"Parameter optimization failed: {e}")
    
    def _negative_log_likelihood(self, params: List[float], matches: pd.DataFrame, 
                               teams: List[str]) -> float:
        """Calculate negative log-likelihood for optimization."""
        try:
            # Extract parameters
            home_adv = params[0]
            rho = params[1]
            
            # Extract team ratings
            team_params = {}
            for i, team in enumerate(teams):
                attack_idx = 2 + i * 2
                defense_idx = 2 + i * 2 + 1
                team_params[team] = {
                    'attack': params[attack_idx],
                    'defense': params[defense_idx]
                }
            
            total_log_likelihood = 0.0
            
            for _, match in matches.iterrows():
                home_team = match['home_team_id']
                away_team = match['away_team_id']
                home_goals = match['home_goals']
                away_goals = match['away_goals']
                days_ago = match['days_ago']
                
                # Calculate expected goals
                home_expected = (team_params[home_team]['attack'] * 
                               team_params[away_team]['defense'] * 
                               math.exp(home_adv))
                away_expected = (team_params[away_team]['attack'] * 
                               team_params[home_team]['defense'])
                
                # Time decay
                weight = math.exp(-self.xi * days_ago)
                
                # Calculate likelihood
                home_likelihood = poisson.pmf(home_goals, home_expected)
                away_likelihood = poisson.pmf(away_goals, away_expected)
                
                # Dixon-Coles correction
                correction = 1.0
                if home_goals <= 1 and away_goals <= 1:
                    if home_goals == 0 and away_goals == 0:
                        correction = 1 - home_adv * rho
                    elif home_goals == 0 and away_goals == 1:
                        correction = 1 + home_adv * rho
                    elif home_goals == 1 and away_goals == 0:
                        correction = 1 + rho
                    elif home_goals == 1 and away_goals == 1:
                        correction = 1 - rho
                
                likelihood = home_likelihood * away_likelihood * correction
                
                if likelihood > 0:
                    total_log_likelihood += weight * math.log(likelihood)
            
            return -total_log_likelihood
            
        except Exception as e:
            logger.error(f"Error in likelihood calculation: {e}")
            return 1e10  # Return large value if calculation fails
    
    def _update_parameters_from_optimization(self, params: List[float], teams: List[str]) -> None:
        """Update model parameters from optimization result."""
        self.home_advantage = params[0]
        self.rho = params[1]
        
        for i, team in enumerate(teams):
            attack_idx = 2 + i * 2
            defense_idx = 2 + i * 2 + 1
            self.team_ratings[team] = {
                'attack': params[attack_idx],
                'defense': params[defense_idx]
            }
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get model state for saving."""
        return {
            'home_advantage': self.home_advantage,
            'rho': self.rho,
            'xi': self.xi,
            'team_ratings': self.team_ratings
        }
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set model state from loading."""
        self.home_advantage = state.get('home_advantage', 0.3)
        self.rho = state.get('rho', 0.0)
        self.xi = state.get('xi', 0.001)
        self.team_ratings = state.get('team_ratings', {})
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for Dixon-Coles model."""
        return {
            'home_advantage': abs(self.home_advantage),
            'team_attack_ratings': 0.4,
            'team_defense_ratings': 0.4,
            'dixon_coles_correlation': abs(self.rho)
        }
