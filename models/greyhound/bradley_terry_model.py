"""
Bradley-Terry model for greyhound racing prediction.
Implements Bradley-Terry model with track conditions, distance preferences,
and recent form analysis.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from scipy.optimize import minimize
import math

from models.base_model import BaseModel

logger = logging.getLogger(__name__)


class GreyhoundBradleyTerryModel(BaseModel):
    """Bradley-Terry model for greyhound racing predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Greyhound Bradley-Terry model."""
        super().__init__(config, 'greyhound')
        
        # Model parameters
        self.base_strength = 1.0  # Base strength for new greyhounds
        
        # Greyhound strengths and preferences
        self.greyhound_strengths = {}  # {greyhound_id: strength}
        self.distance_preferences = {}  # {greyhound_id: {distance: preference}}
        self.track_preferences = {}  # {greyhound_id: {track_id: preference}}

        # Enhanced greyhound statistics
        self.greyhound_stats = {}  # {greyhound_id: stats_dict}
        self.speed_ratings = {}  # {greyhound_id: {distance: rating}}
        self.weight_data = {}  # {greyhound_id: weight_info}
        self.going_preferences = {}  # {greyhound_id: {going: performance}}
        
        # Track and condition factors
        self.track_biases = {}  # {track_id: {trap_position: bias}}
        self.condition_effects = {
            'fast': 1.0,
            'good': 0.95,
            'slow': 0.85,
            'heavy': 0.75
        }
        
        # Form analysis parameters
        self.form_window = 6  # Number of recent races for form
        self.form_weight = 0.3  # Weight of recent form
        self.time_decay = 0.95  # Daily decay factor for old performances
        
        # Training parameters
        self.max_iterations = 500
        self.convergence_tolerance = 1e-6

        # Feature importance weights (updated for enhanced model)
        self.feature_importance = {
            'greyhound_strength': 0.30,  # Base greyhound rating
            'speed_rating': 0.20,        # Speed ratings by distance
            'distance_preference': 0.15, # Distance-specific performance
            'track_preference': 0.10,    # Track-specific performance
            'going_preference': 0.10,    # Track condition preferences
            'trap_bias': 0.05,          # Trap position advantages
            'weight_adjustment': 0.05,   # Weight-based adjustments
            'recent_form': 0.05         # Recent performance trend
        }

        logger.info("Greyhound Bradley-Terry model initialized")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train the Bradley-Terry model on historical race data.
        
        Args:
            training_data: DataFrame with columns: race_id, greyhound_id, 
                          finishing_position, trap, distance, track_id, 
                          track_condition, race_date
        """
        logger.info(f"Training Greyhound Bradley-Terry model on {len(training_data)} race results")
        
        # Prepare data
        races = self._prepare_training_data(training_data)
        
        # Initialize greyhound strengths
        self._initialize_greyhound_strengths(races)
        
        # Optimize strengths using maximum likelihood
        self._optimize_strengths(races)
        
        # Calculate preferences and biases
        self._calculate_distance_preferences(races)
        self._calculate_track_preferences(races)
        self._calculate_track_biases(races)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Greyhound Bradley-Terry model training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Predict race outcome probabilities.
        
        Args:
            fixture_data: Dictionary with greyhounds list, distance, track_id, 
                         track_condition, race_date
            
        Returns:
            Dictionary with win probabilities for each greyhound
        """
        if not self.is_trained:
            logger.warning("Model not trained, returning uniform probabilities")
            greyhounds = fixture_data.get('greyhounds', [])
            if not greyhounds:
                return {}
            uniform_prob = 1.0 / len(greyhounds)
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        greyhounds = fixture_data.get('greyhounds', [])
        distance = fixture_data.get('distance', 500)
        track_id = fixture_data.get('track_id')
        track_condition = fixture_data.get('track_condition', 'good')
        race_date = fixture_data.get('race_date', datetime.now())
        
        if not greyhounds:
            logger.error("No greyhounds in fixture data")
            return {}
        
        # Calculate adjusted strengths for each greyhound
        adjusted_strengths = {}
        
        for greyhound_info in greyhounds:
            greyhound_id = greyhound_info['greyhound_id']
            trap = greyhound_info.get('trap', 1)
            
            # Base strength
            base_strength = self.greyhound_strengths.get(greyhound_id, self.base_strength)
            
            # Distance preference adjustment
            distance_adj = self._get_distance_adjustment(greyhound_id, distance)
            
            # Track preference adjustment
            track_adj = self._get_track_adjustment(greyhound_id, track_id)
            
            # Track condition adjustment
            condition_adj = self.condition_effects.get(track_condition.lower(), 1.0)
            
            # Trap bias adjustment
            trap_bias = self._get_trap_bias(track_id, trap)
            
            # Recent form adjustment
            form_adj = self._get_form_adjustment(greyhound_id, race_date)

            # Enhanced adjustments from scraped stats
            speed_rating_adj = self.get_speed_rating_adjustment(greyhound_id, distance)
            weight_adj = self.get_weight_adjustment(greyhound_id)
            going_adj = self.get_going_adjustment(greyhound_id, track_condition)

            # Calculate final adjusted strength
            adjusted_strength = (base_strength * distance_adj * track_adj *
                               condition_adj * trap_bias * form_adj *
                               speed_rating_adj * weight_adj * going_adj)
            
            adjusted_strengths[greyhound_id] = max(0.01, adjusted_strength)
        
        # Calculate win probabilities using Bradley-Terry formula
        probabilities = self._calculate_bradley_terry_probabilities(adjusted_strengths)
        
        # Validate and normalize
        probabilities = self.normalize_probabilities(probabilities)
        
        if not self.validate_prediction(probabilities):
            logger.warning("Invalid prediction, returning uniform probabilities")
            uniform_prob = 1.0 / len(greyhounds)
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        return probabilities
    
    def update_ratings(self, race_result: Dict[str, Any]) -> None:
        """
        Update greyhound strengths based on race result.
        
        Args:
            race_result: Dictionary with race_id, results list with greyhound_id,
                        finishing_position, distance, track_id, race_date
        """
        results = race_result.get('results', [])
        if not results:
            logger.error("No results in race result")
            return
        
        race_date = race_result.get('race_date', datetime.now())
        
        # Simple strength update based on performance vs expectation
        learning_rate = 0.1
        
        # Get expected finishing positions
        greyhounds_data = []
        for result in results:
            greyhound_id = result['greyhound_id']
            if greyhound_id not in self.greyhound_strengths:
                self.greyhound_strengths[greyhound_id] = self.base_strength
            
            greyhounds_data.append({
                'greyhound_id': greyhound_id,
                'trap': result.get('trap', 1)
            })
        
        # Create fixture data for prediction
        fixture_data = {
            'greyhounds': greyhounds_data,
            'distance': race_result.get('distance', 500),
            'track_id': race_result.get('track_id'),
            'track_condition': race_result.get('track_condition', 'good'),
            'race_date': race_date
        }
        
        # Get expected probabilities
        expected_probs = self.predict(fixture_data)
        
        # Update strengths based on actual vs expected performance
        for result in results:
            greyhound_id = result['greyhound_id']
            actual_position = result['finishing_position']
            
            # Convert position to performance score (1st = 1.0, last = 0.0)
            num_runners = len(results)
            performance_score = (num_runners - actual_position) / (num_runners - 1)
            
            # Expected performance based on win probability
            expected_performance = expected_probs.get(greyhound_id, 1.0 / num_runners)
            
            # Update strength
            strength_update = learning_rate * (performance_score - expected_performance)
            self.greyhound_strengths[greyhound_id] += strength_update
            
            # Ensure strength stays positive
            self.greyhound_strengths[greyhound_id] = max(0.1, self.greyhound_strengths[greyhound_id])
        
        # Update form history
        for result in results:
            self._update_form_history(result['greyhound_id'], race_result, result)
    
    def _prepare_training_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare training data for optimization."""
        required_cols = ['race_id', 'greyhound_id', 'finishing_position', 'race_date']
        for col in required_cols:
            if col not in data.columns:
                raise ValueError(f"Missing required column: {col}")
        
        # Convert race_date to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(data['race_date']):
            data['race_date'] = pd.to_datetime(data['race_date'])
        
        # Sort by date
        data = data.sort_values('race_date').copy()
        
        # Add default values for missing columns
        if 'distance' not in data.columns:
            data['distance'] = 500
        if 'trap' not in data.columns:
            data['trap'] = 1
        if 'track_condition' not in data.columns:
            data['track_condition'] = 'good'
        
        return data
    
    def _initialize_greyhound_strengths(self, races: pd.DataFrame) -> None:
        """Initialize greyhound strengths to base value."""
        greyhounds = races['greyhound_id'].unique()
        
        for greyhound in greyhounds:
            self.greyhound_strengths[greyhound] = self.base_strength
            
            # Initialize form history
            if not hasattr(self, 'form_history'):
                self.form_history = {}
            self.form_history[greyhound] = []
        
        logger.info(f"Initialized strengths for {len(greyhounds)} greyhounds")
    
    def _optimize_strengths(self, races: pd.DataFrame) -> None:
        """Optimize greyhound strengths using maximum likelihood estimation."""
        logger.info("Optimizing Bradley-Terry strengths...")
        
        # Group races
        race_groups = races.groupby('race_id')
        
        # Initial parameters (log strengths for optimization)
        greyhounds = sorted(self.greyhound_strengths.keys())
        initial_params = [math.log(self.greyhound_strengths[g]) for g in greyhounds]
        
        try:
            result = minimize(
                self._negative_log_likelihood,
                initial_params,
                args=(race_groups, greyhounds),
                method='L-BFGS-B',
                options={'maxiter': self.max_iterations}
            )
            
            if result.success:
                # Update strengths from optimized parameters
                for i, greyhound in enumerate(greyhounds):
                    self.greyhound_strengths[greyhound] = math.exp(result.x[i])
                
                logger.info("Strength optimization completed successfully")
            else:
                logger.warning("Strength optimization did not converge")
                
        except Exception as e:
            logger.error(f"Strength optimization failed: {e}")
    
    def _negative_log_likelihood(self, log_strengths: List[float], 
                               race_groups, greyhounds: List[str]) -> float:
        """Calculate negative log-likelihood for optimization."""
        try:
            # Convert log strengths to strengths
            strengths = {greyhounds[i]: math.exp(log_strengths[i]) 
                        for i in range(len(greyhounds))}
            
            total_log_likelihood = 0.0
            
            for race_id, race_data in race_groups:
                race_greyhounds = race_data['greyhound_id'].tolist()
                positions = race_data['finishing_position'].tolist()
                
                # Calculate likelihood for this race
                race_likelihood = self._calculate_race_likelihood(
                    race_greyhounds, positions, strengths
                )
                
                if race_likelihood > 0:
                    total_log_likelihood += math.log(race_likelihood)
            
            return -total_log_likelihood
            
        except Exception as e:
            logger.error(f"Error in likelihood calculation: {e}")
            return 1e10
    
    def _calculate_race_likelihood(self, greyhounds: List[str], 
                                 positions: List[int], 
                                 strengths: Dict[str, float]) -> float:
        """Calculate likelihood for a single race result."""
        # Bradley-Terry likelihood for ranking
        likelihood = 1.0
        
        # Sort greyhounds by finishing position
        sorted_results = sorted(zip(greyhounds, positions), key=lambda x: x[1])
        
        for i in range(len(sorted_results)):
            winner_id = sorted_results[i][0]
            winner_strength = strengths.get(winner_id, self.base_strength)
            
            # Calculate probability of this greyhound beating all remaining
            remaining_strength_sum = sum(
                strengths.get(sorted_results[j][0], self.base_strength)
                for j in range(i, len(sorted_results))
            )
            
            if remaining_strength_sum > 0:
                prob = winner_strength / remaining_strength_sum
                likelihood *= prob
        
        return likelihood
    
    def _calculate_distance_preferences(self, races: pd.DataFrame) -> None:
        """Calculate distance preferences for each greyhound."""
        for greyhound_id in self.greyhound_strengths.keys():
            greyhound_races = races[races['greyhound_id'] == greyhound_id]
            
            if len(greyhound_races) < 3:
                self.distance_preferences[greyhound_id] = {}
                continue
            
            # Group by distance and calculate average performance
            distance_performance = {}
            
            for distance in greyhound_races['distance'].unique():
                distance_races = greyhound_races[greyhound_races['distance'] == distance]
                
                if len(distance_races) < 2:
                    continue
                
                # Calculate average finishing position (lower is better)
                avg_position = distance_races['finishing_position'].mean()
                
                # Convert to preference score (higher is better)
                # Assume 8 runners on average
                preference = (8 - avg_position) / 7
                distance_performance[distance] = max(0.1, preference)
            
            self.distance_preferences[greyhound_id] = distance_performance
    
    def _calculate_track_preferences(self, races: pd.DataFrame) -> None:
        """Calculate track preferences for each greyhound."""
        for greyhound_id in self.greyhound_strengths.keys():
            greyhound_races = races[races['greyhound_id'] == greyhound_id]
            
            if 'track_id' not in races.columns:
                self.track_preferences[greyhound_id] = {}
                continue
            
            track_performance = {}
            
            for track_id in greyhound_races['track_id'].unique():
                if pd.isna(track_id):
                    continue
                    
                track_races = greyhound_races[greyhound_races['track_id'] == track_id]
                
                if len(track_races) < 2:
                    continue
                
                avg_position = track_races['finishing_position'].mean()
                preference = (8 - avg_position) / 7
                track_performance[track_id] = max(0.1, preference)
            
            self.track_preferences[greyhound_id] = track_performance
    
    def _calculate_track_biases(self, races: pd.DataFrame) -> None:
        """Calculate trap position biases for each track."""
        if 'track_id' not in races.columns or 'trap' not in races.columns:
            return
        
        for track_id in races['track_id'].unique():
            if pd.isna(track_id):
                continue
                
            track_races = races[races['track_id'] == track_id]
            trap_performance = {}
            
            for trap in track_races['trap'].unique():
                if pd.isna(trap):
                    continue
                    
                trap_races = track_races[track_races['trap'] == trap]
                
                if len(trap_races) < 5:
                    continue
                
                # Calculate win rate for this trap
                wins = len(trap_races[trap_races['finishing_position'] == 1])
                win_rate = wins / len(trap_races)
                
                # Expected win rate (assuming equal probability)
                expected_win_rate = 1.0 / 8  # Assume 8 traps on average
                
                # Bias is relative to expected
                bias = win_rate / expected_win_rate
                trap_performance[trap] = max(0.5, min(2.0, bias))
            
            self.track_biases[track_id] = trap_performance
    
    def _get_distance_adjustment(self, greyhound_id: str, distance: int) -> float:
        """Get distance preference adjustment."""
        preferences = self.distance_preferences.get(greyhound_id, {})
        
        if not preferences:
            return 1.0
        
        # Find closest distance in preferences
        closest_distance = min(preferences.keys(), 
                             key=lambda d: abs(d - distance),
                             default=distance)
        
        return preferences.get(closest_distance, 1.0)
    
    def _get_track_adjustment(self, greyhound_id: str, track_id: str) -> float:
        """Get track preference adjustment."""
        if not track_id:
            return 1.0
        
        preferences = self.track_preferences.get(greyhound_id, {})
        return preferences.get(track_id, 1.0)
    
    def _get_trap_bias(self, track_id: str, trap: int) -> float:
        """Get trap position bias."""
        if not track_id:
            return 1.0
        
        biases = self.track_biases.get(track_id, {})
        return biases.get(trap, 1.0)
    
    def _get_form_adjustment(self, greyhound_id: str, race_date: datetime) -> float:
        """Get recent form adjustment."""
        if not hasattr(self, 'form_history'):
            return 1.0
        
        form_history = self.form_history.get(greyhound_id, [])
        
        # Get recent races
        recent_races = [
            race for race in form_history
            if race['date'] < race_date and 
               (race_date - race['date']).days <= 30
        ]
        
        if len(recent_races) < 2:
            return 1.0
        
        # Take most recent races
        recent_races = sorted(recent_races, key=lambda x: x['date'], reverse=True)
        recent_races = recent_races[:self.form_window]
        
        # Calculate form score
        form_score = 0.0
        total_weight = 0.0
        
        for i, race in enumerate(recent_races):
            weight = (self.time_decay ** i)
            performance = race['performance_score']
            form_score += weight * performance
            total_weight += weight
        
        if total_weight == 0:
            return 1.0
        
        avg_form = form_score / total_weight
        
        # Convert to adjustment factor
        form_adjustment = 0.5 + (avg_form * self.form_weight)
        return max(0.3, min(1.7, form_adjustment))
    
    def _calculate_bradley_terry_probabilities(self, strengths: Dict[str, float]) -> Dict[str, float]:
        """Calculate win probabilities using Bradley-Terry model."""
        total_strength = sum(strengths.values())
        
        if total_strength == 0:
            uniform_prob = 1.0 / len(strengths)
            return {greyhound_id: uniform_prob for greyhound_id in strengths.keys()}
        
        probabilities = {}
        for greyhound_id, strength in strengths.items():
            probabilities[greyhound_id] = strength / total_strength
        
        return probabilities
    
    def _update_form_history(self, greyhound_id: str, race_result: Dict[str, Any], 
                           individual_result: Dict[str, Any]) -> None:
        """Update form history for greyhound."""
        if not hasattr(self, 'form_history'):
            self.form_history = {}
        
        if greyhound_id not in self.form_history:
            self.form_history[greyhound_id] = []
        
        # Calculate performance score
        position = individual_result['finishing_position']
        num_runners = len(race_result.get('results', []))
        performance_score = (num_runners - position) / max(1, num_runners - 1)
        
        form_record = {
            'date': race_result['race_date'],
            'position': position,
            'num_runners': num_runners,
            'performance_score': performance_score,
            'distance': race_result.get('distance', 500),
            'track_id': race_result.get('track_id')
        }
        
        self.form_history[greyhound_id].append(form_record)
        
        # Keep only recent history
        if len(self.form_history[greyhound_id]) > 20:
            self.form_history[greyhound_id] = self.form_history[greyhound_id][-20:]
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get model state for saving."""
        return {
            'base_strength': self.base_strength,
            'greyhound_strengths': self.greyhound_strengths,
            'distance_preferences': self.distance_preferences,
            'track_preferences': self.track_preferences,
            'track_biases': self.track_biases,
            'form_history': getattr(self, 'form_history', {}),
            'greyhound_stats': self.greyhound_stats,
            'speed_ratings': self.speed_ratings,
            'weight_data': self.weight_data,
            'going_preferences': self.going_preferences
        }
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set model state from loading."""
        self.base_strength = state.get('base_strength', 1.0)
        self.greyhound_strengths = state.get('greyhound_strengths', {})
        self.distance_preferences = state.get('distance_preferences', {})
        self.track_preferences = state.get('track_preferences', {})
        self.track_biases = state.get('track_biases', {})
        self.form_history = state.get('form_history', {})
        self.greyhound_stats = state.get('greyhound_stats', {})
        self.speed_ratings = state.get('speed_ratings', {})
        self.weight_data = state.get('weight_data', {})
        self.going_preferences = state.get('going_preferences', {})
    
    def update_greyhound_stats(self, greyhound_id: str, stats: Dict[str, Any]) -> None:
        """
        Update greyhound statistics from scraped data.

        Args:
            greyhound_id: ID of the greyhound
            stats: Statistics dictionary from scraper
        """
        logger.info(f"Updating stats for greyhound {greyhound_id}")

        # Store complete stats
        self.greyhound_stats[greyhound_id] = stats

        # Extract and store speed ratings
        if 'speed_ratings' in stats:
            self.speed_ratings[greyhound_id] = stats['speed_ratings']

        # Extract and store weight data
        if 'weight_data' in stats:
            self.weight_data[greyhound_id] = stats['weight_data']

        # Extract and store going preferences
        if 'going_performance' in stats:
            self.going_preferences[greyhound_id] = stats['going_performance']

        # Update distance preferences from scraped data
        if 'distance_performance' in stats:
            distance_prefs = {}
            for distance, perf in stats['distance_performance'].items():
                if perf.get('runs', 0) > 0:
                    # Use win rate as preference score
                    distance_prefs[distance] = perf['win_rate']

            if distance_prefs:
                self.distance_preferences[greyhound_id] = distance_prefs

    def get_speed_rating_adjustment(self, greyhound_id: str, distance: int) -> float:
        """
        Get speed rating adjustment for a specific distance.

        Args:
            greyhound_id: ID of the greyhound
            distance: Race distance in meters

        Returns:
            Speed rating adjustment factor
        """
        if greyhound_id not in self.speed_ratings:
            return 1.0

        ratings = self.speed_ratings[greyhound_id]

        if not ratings:
            return 1.0

        # Find closest distance rating (convert string keys to int)
        distance_keys = [int(float(d)) for d in ratings.keys()]
        closest_distance = min(distance_keys,
                             key=lambda d: abs(d - distance),
                             default=distance)

        # Convert back to string for lookup
        closest_distance_str = str(closest_distance)

        rating = ratings.get(closest_distance_str, 50.0)  # Default rating

        # Convert rating to adjustment factor
        # Assume ratings are 0-100, with 50 being average
        # Higher ratings get positive adjustment
        adjustment = 0.8 + (rating / 100.0) * 0.4  # Range: 0.8 to 1.2

        return max(0.5, min(1.5, adjustment))

    def get_weight_adjustment(self, greyhound_id: str) -> float:
        """
        Get weight-based adjustment factor.

        Args:
            greyhound_id: ID of the greyhound

        Returns:
            Weight adjustment factor
        """
        if greyhound_id not in self.weight_data:
            return 1.0

        weight_info = self.weight_data[greyhound_id]
        current_weight = weight_info.get('current_weight')
        avg_weight = weight_info.get('avg_weight')

        if not current_weight or not avg_weight:
            return 1.0

        # Calculate weight difference from average
        weight_diff = current_weight - avg_weight

        # Lighter than average is generally better (up to a point)
        # Heavier than average is generally worse
        if weight_diff < -1.0:  # Significantly lighter
            adjustment = 1.05
        elif weight_diff < 0:  # Slightly lighter
            adjustment = 1.02
        elif weight_diff > 1.0:  # Significantly heavier
            adjustment = 0.95
        elif weight_diff > 0:  # Slightly heavier
            adjustment = 0.98
        else:  # At average weight
            adjustment = 1.0

        return adjustment

    def get_going_adjustment(self, greyhound_id: str, track_condition: str) -> float:
        """
        Get going (track condition) preference adjustment.

        Args:
            greyhound_id: ID of the greyhound
            track_condition: Track condition (fast, good, slow, heavy)

        Returns:
            Going preference adjustment factor
        """
        if greyhound_id not in self.going_preferences:
            return 1.0

        going_prefs = self.going_preferences[greyhound_id]
        condition_lower = track_condition.lower()

        if condition_lower not in going_prefs:
            return 1.0

        perf = going_prefs[condition_lower]
        win_rate = perf.get('win_rate', 0)
        runs = perf.get('runs', 0)

        if runs < 3:  # Not enough data
            return 1.0

        # Convert win rate to adjustment factor
        # Average win rate is around 12.5% (1 in 8)
        avg_win_rate = 0.125

        if win_rate > avg_win_rate * 1.5:  # Strong on this going
            adjustment = 1.15
        elif win_rate > avg_win_rate:  # Above average
            adjustment = 1.05
        elif win_rate < avg_win_rate * 0.5:  # Poor on this going
            adjustment = 0.85
        else:  # Below average
            adjustment = 0.95

        return adjustment

    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for Bradley-Terry model."""
        return {
            'greyhound_strength': 0.3,
            'speed_rating': 0.2,
            'distance_preference': 0.15,
            'track_preference': 0.1,
            'going_preference': 0.1,
            'trap_bias': 0.05,
            'weight_adjustment': 0.05,
            'recent_form': 0.05
        }
