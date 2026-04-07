"""
Greyhound ensemble model combining multiple prediction methods.
Combines Bradley-Terry, form analysis, and track-specific models.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from models.base_model import BaseModel
from models.greyhound.bradley_terry_model import GreyhoundBradleyTerryModel

logger = logging.getLogger(__name__)


class GreyhoundEnsemble(BaseModel):
    """Ensemble model for greyhound racing predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Greyhound ensemble model."""
        super().__init__(config, 'greyhound')
        
        # Component models
        self.bradley_terry_model = GreyhoundBradleyTerryModel(config)
        
        # Model weights (from config)
        model_weights = self.model_config.get('weights', {})
        self.weights = {
            'bradley_terry': model_weights.get('bradley_terry', 0.4),
            'form_analyzer': model_weights.get('form_analyzer', 0.3),
            'speed_ratings': model_weights.get('speed_ratings', 0.3)
        }
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        if total_weight > 0:
            self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        # Performance tracking
        self.model_performance = {
            'bradley_terry': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'form_analyzer': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'speed_ratings': {'predictions': 0, 'correct': 0, 'log_loss': 0.0}
        }
        
        # Track-specific factors
        self.track_volatility = {}  # Track how predictable each track is
        
        logger.info(f"Greyhound ensemble initialized with weights: {self.weights}")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """Train all component models."""
        logger.info("Training greyhound ensemble models...")
        
        # Train Bradley-Terry model
        try:
            self.bradley_terry_model.train(training_data)
            logger.info("Bradley-Terry model training completed")
        except Exception as e:
            logger.error(f"Bradley-Terry model training failed: {e}")
        
        # Calculate track volatility
        self._calculate_track_volatility(training_data)
        
        # TODO: Train other models when implemented
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Greyhound ensemble training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """Make ensemble prediction for greyhound race."""
        if not self.is_trained:
            logger.warning("Ensemble not trained, returning uniform probabilities")
            greyhounds = fixture_data.get('greyhounds', [])
            if not greyhounds:
                return {}
            uniform_prob = 1.0 / len(greyhounds)
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        predictions = {}
        valid_models = []
        
        # Get Bradley-Terry prediction
        try:
            bt_pred = self.bradley_terry_model.predict(fixture_data)
            if self.validate_prediction(bt_pred):
                predictions['bradley_terry'] = bt_pred
                valid_models.append('bradley_terry')
        except Exception as e:
            logger.warning(f"Bradley-Terry prediction failed: {e}")
        
        # Get form analyzer prediction
        try:
            form_pred = self._form_analyzer_predict(fixture_data)
            if self.validate_prediction(form_pred):
                predictions['form_analyzer'] = form_pred
                valid_models.append('form_analyzer')
        except Exception as e:
            logger.warning(f"Form analyzer prediction failed: {e}")
        
        # Get speed ratings prediction
        try:
            speed_pred = self._speed_ratings_predict(fixture_data)
            if self.validate_prediction(speed_pred):
                predictions['speed_ratings'] = speed_pred
                valid_models.append('speed_ratings')
        except Exception as e:
            logger.warning(f"Speed ratings prediction failed: {e}")
        
        if not predictions:
            logger.warning("No valid model predictions, returning uniform probabilities")
            greyhounds = fixture_data.get('greyhounds', [])
            uniform_prob = 1.0 / len(greyhounds) if greyhounds else 0.0
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        # Calculate ensemble prediction
        ensemble_pred = self._combine_predictions(predictions, valid_models, fixture_data)
        
        # Validate and normalize
        ensemble_pred = self.normalize_probabilities(ensemble_pred)
        
        if not self.validate_prediction(ensemble_pred):
            logger.warning("Invalid ensemble prediction, returning uniform probabilities")
            greyhounds = fixture_data.get('greyhounds', [])
            uniform_prob = 1.0 / len(greyhounds) if greyhounds else 0.0
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        return ensemble_pred
    
    def update_ratings(self, race_result: Dict[str, Any]) -> None:
        """Update all component models."""
        # Update Bradley-Terry model
        try:
            self.bradley_terry_model.update_ratings(race_result)
        except Exception as e:
            logger.warning(f"Bradley-Terry model update failed: {e}")
        
        # Update performance tracking
        self._update_ensemble_performance(race_result)
    
    def _form_analyzer_predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Form-based prediction focusing on recent performance trends.
        Simplified implementation.
        """
        greyhounds = fixture_data.get('greyhounds', [])
        if not greyhounds:
            return {}
        
        # Simple form analysis based on recent race positions
        form_scores = {}
        
        for greyhound_info in greyhounds:
            greyhound_id = greyhound_info['greyhound_id']
            
            # Get recent form from Bradley-Terry model's form history
            if hasattr(self.bradley_terry_model, 'form_history'):
                form_history = self.bradley_terry_model.form_history.get(greyhound_id, [])
                
                if len(form_history) >= 3:
                    # Calculate form score from recent races
                    recent_races = sorted(form_history, key=lambda x: x['date'], reverse=True)[:5]
                    form_score = np.mean([race['performance_score'] for race in recent_races])
                else:
                    form_score = 0.5  # Neutral form for new greyhounds
            else:
                form_score = 0.5
            
            form_scores[greyhound_id] = max(0.1, form_score)
        
        # Convert to probabilities
        total_score = sum(form_scores.values())
        if total_score == 0:
            uniform_prob = 1.0 / len(greyhounds)
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        probabilities = {gid: score / total_score for gid, score in form_scores.items()}
        return probabilities
    
    def _speed_ratings_predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Speed ratings prediction based on historical times.
        Simplified implementation.
        """
        greyhounds = fixture_data.get('greyhounds', [])
        distance = fixture_data.get('distance', 500)
        
        if not greyhounds:
            return {}
        
        # Simple speed rating based on distance preference from Bradley-Terry model
        speed_ratings = {}
        
        for greyhound_info in greyhounds:
            greyhound_id = greyhound_info['greyhound_id']
            
            # Get distance preference as proxy for speed rating
            if hasattr(self.bradley_terry_model, 'distance_preferences'):
                distance_prefs = self.bradley_terry_model.distance_preferences.get(greyhound_id, {})
                
                # Find closest distance
                if distance_prefs:
                    closest_distance = min(distance_prefs.keys(), 
                                         key=lambda d: abs(d - distance),
                                         default=distance)
                    speed_rating = distance_prefs.get(closest_distance, 1.0)
                else:
                    speed_rating = 1.0
            else:
                speed_rating = 1.0
            
            # Apply track condition adjustment
            track_condition = fixture_data.get('track_condition', 'good')
            condition_factor = {
                'fast': 1.1,
                'good': 1.0,
                'slow': 0.9,
                'heavy': 0.8
            }.get(track_condition.lower(), 1.0)
            
            speed_ratings[greyhound_id] = speed_rating * condition_factor
        
        # Convert to probabilities
        total_rating = sum(speed_ratings.values())
        if total_rating == 0:
            uniform_prob = 1.0 / len(greyhounds)
            return {g['greyhound_id']: uniform_prob for g in greyhounds}
        
        probabilities = {gid: rating / total_rating for gid, rating in speed_ratings.items()}
        return probabilities
    
    def _combine_predictions(self, predictions: Dict[str, Dict[str, float]], 
                           valid_models: List[str], 
                           fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """Combine predictions with track-aware weighting."""
        track_id = fixture_data.get('track_id')
        
        # Adjust weights based on track volatility
        adjusted_weights = self._get_track_adjusted_weights(track_id, valid_models)
        
        # Get all greyhound IDs
        all_greyhounds = set()
        for model_pred in predictions.values():
            all_greyhounds.update(model_pred.keys())
        
        # Combine predictions
        ensemble_pred = {}
        
        for greyhound_id in all_greyhounds:
            weighted_prob = 0.0
            
            for model in valid_models:
                model_pred = predictions[model]
                model_prob = model_pred.get(greyhound_id, 0.0)
                weight = adjusted_weights[model]
                weighted_prob += weight * model_prob
            
            ensemble_pred[greyhound_id] = weighted_prob
        
        return ensemble_pred
    
    def _get_track_adjusted_weights(self, track_id: str, valid_models: List[str]) -> Dict[str, float]:
        """Get track-adjusted weights for models."""
        adjusted_weights = {}
        
        # Get track volatility (higher volatility = less predictable)
        track_volatility = self.track_volatility.get(track_id, 0.5)
        
        for model in valid_models:
            base_weight = self.weights.get(model, 0.0)
            
            # Adjust weight based on track volatility and model type
            if model == 'bradley_terry':
                # Bradley-Terry is more reliable on predictable tracks
                adjustment = 1.0 + (0.5 - track_volatility)
            elif model == 'form_analyzer':
                # Form analysis is more important on volatile tracks
                adjustment = 1.0 + track_volatility
            elif model == 'speed_ratings':
                # Speed ratings are consistent across tracks
                adjustment = 1.0
            else:
                adjustment = 1.0
            
            adjusted_weights[model] = base_weight * adjustment
        
        # Normalize weights
        total_weight = sum(adjusted_weights.values())
        if total_weight > 0:
            adjusted_weights = {k: v / total_weight for k, v in adjusted_weights.items()}
        
        return adjusted_weights
    
    def _calculate_track_volatility(self, training_data: pd.DataFrame) -> None:
        """Calculate volatility (unpredictability) for each track."""
        if 'track_id' not in training_data.columns:
            return
        
        for track_id in training_data['track_id'].unique():
            if pd.isna(track_id):
                continue
            
            track_races = training_data[training_data['track_id'] == track_id]
            
            if len(track_races) < 20:  # Need sufficient data
                self.track_volatility[track_id] = 0.5  # Default volatility
                continue
            
            # Calculate volatility based on favorite performance
            # Group by race and find favorites (position 1)
            race_groups = track_races.groupby('race_id')
            favorite_wins = 0
            total_races = 0
            
            for race_id, race_data in race_groups:
                if len(race_data) < 4:  # Need reasonable field size
                    continue
                
                # Assume trap 1 is often the favorite (simplified)
                trap_1_results = race_data[race_data.get('trap', 0) == 1]
                if len(trap_1_results) > 0:
                    if trap_1_results.iloc[0]['finishing_position'] == 1:
                        favorite_wins += 1
                    total_races += 1
            
            if total_races > 0:
                favorite_win_rate = favorite_wins / total_races
                # Higher favorite win rate = lower volatility
                volatility = 1.0 - favorite_win_rate
                self.track_volatility[track_id] = max(0.1, min(0.9, volatility))
            else:
                self.track_volatility[track_id] = 0.5
    
    def _update_ensemble_performance(self, race_result: Dict[str, Any]) -> None:
        """Update performance tracking."""
        results = race_result.get('results', [])
        if not results:
            return
        
        # Find winner
        winner_result = min(results, key=lambda x: x['finishing_position'])
        winner_id = winner_result['greyhound_id']
        
        # Create fixture data for prediction
        greyhounds_data = [{'greyhound_id': r['greyhound_id'], 'trap': r.get('trap', 1)} 
                          for r in results]
        
        fixture_data = {
            'greyhounds': greyhounds_data,
            'distance': race_result.get('distance', 500),
            'track_id': race_result.get('track_id'),
            'track_condition': race_result.get('track_condition', 'good')
        }
        
        # Update model performances
        try:
            bt_pred = self.bradley_terry_model.predict(fixture_data)
            self._update_model_performance('bradley_terry', bt_pred, winner_id)
        except Exception as e:
            logger.warning(f"Failed to update Bradley-Terry performance: {e}")
        
        try:
            form_pred = self._form_analyzer_predict(fixture_data)
            self._update_model_performance('form_analyzer', form_pred, winner_id)
        except Exception as e:
            logger.warning(f"Failed to update form analyzer performance: {e}")
        
        try:
            speed_pred = self._speed_ratings_predict(fixture_data)
            self._update_model_performance('speed_ratings', speed_pred, winner_id)
        except Exception as e:
            logger.warning(f"Failed to update speed ratings performance: {e}")
    
    def _update_model_performance(self, model_name: str, prediction: Dict[str, float], 
                                winner_id: str) -> None:
        """Update performance metrics for a specific model."""
        if model_name not in self.model_performance:
            return
        
        perf = self.model_performance[model_name]
        perf['predictions'] += 1
        
        # Check if prediction was correct (highest probability greyhound won)
        if prediction:
            predicted_winner = max(prediction.keys(), key=lambda k: prediction[k])
            if predicted_winner == winner_id:
                perf['correct'] += 1
            
            # Update log loss
            winner_prob = prediction.get(winner_id, 1e-10)
            perf['log_loss'] += -np.log(winner_prob + 1e-10)
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get ensemble model state for saving."""
        state = {
            'weights': self.weights,
            'model_performance': self.model_performance,
            'track_volatility': self.track_volatility
        }
        
        # Add component model states
        try:
            state['bradley_terry_model_state'] = self.bradley_terry_model._get_model_state()
        except Exception as e:
            logger.warning(f"Failed to get Bradley-Terry model state: {e}")
        
        return state
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set ensemble model state from loading."""
        self.weights = state.get('weights', self.weights)
        self.model_performance = state.get('model_performance', self.model_performance)
        self.track_volatility = state.get('track_volatility', {})
        
        # Restore component model states
        if 'bradley_terry_model_state' in state:
            try:
                self.bradley_terry_model._set_model_state(state['bradley_terry_model_state'])
            except Exception as e:
                logger.warning(f"Failed to set Bradley-Terry model state: {e}")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for greyhound ensemble."""
        importance = {}
        
        # Get Bradley-Terry model importance
        try:
            bt_importance = self.bradley_terry_model.get_feature_importance()
            bt_weight = self.weights.get('bradley_terry', 0.0)
            
            for feature, imp in bt_importance.items():
                importance[f"bradley_terry_{feature}"] = imp * bt_weight
        except Exception as e:
            logger.warning(f"Failed to get Bradley-Terry feature importance: {e}")
        
        # Add ensemble-specific features
        importance['recent_form_analysis'] = 0.2
        importance['speed_ratings'] = 0.15
        importance['track_volatility_adjustment'] = 0.1
        
        return importance
