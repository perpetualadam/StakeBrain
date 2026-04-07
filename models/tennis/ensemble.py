"""
Tennis ensemble model combining multiple prediction methods.
Combines Elo, surface-specific models, and machine learning models.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from models.base_model import BaseModel
from models.tennis.elo_model import TennisEloModel

logger = logging.getLogger(__name__)


class TennisEnsemble(BaseModel):
    """Ensemble model for tennis predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Tennis ensemble model."""
        super().__init__(config, 'tennis')
        
        # Component models
        self.elo_model = TennisEloModel(config)
        
        # Model weights (from config)
        model_weights = self.model_config.get('weights', {})
        self.weights = {
            'elo': model_weights.get('elo', 0.5),
            'surface_specialist': model_weights.get('surface_specialist', 0.3),
            'ml_model': model_weights.get('ml_model', 0.2)
        }
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        if total_weight > 0:
            self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        # Performance tracking
        self.model_performance = {
            'elo': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'surface_specialist': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'ml_model': {'predictions': 0, 'correct': 0, 'log_loss': 0.0}
        }
        
        # Surface-specific adjustments
        self.surface_factors = {
            'hard': 1.0,
            'clay': 1.1,  # Slightly more predictable
            'grass': 0.9,  # More volatile
            'carpet': 1.0
        }
        
        logger.info(f"Tennis ensemble initialized with weights: {self.weights}")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """Train all component models."""
        logger.info("Training tennis ensemble models...")
        
        # Train Elo model
        try:
            self.elo_model.train(training_data)
            logger.info("Elo model training completed")
        except Exception as e:
            logger.error(f"Elo model training failed: {e}")
        
        # TODO: Train other models when implemented
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Tennis ensemble training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """Make ensemble prediction for tennis match."""
        if not self.is_trained:
            logger.warning("Ensemble not trained, returning uniform probabilities")
            return {'player1': 0.5, 'player2': 0.5}
        
        predictions = {}
        valid_models = []
        
        # Get Elo prediction
        try:
            elo_pred = self.elo_model.predict(fixture_data)
            if self.validate_prediction(elo_pred):
                predictions['elo'] = elo_pred
                valid_models.append('elo')
        except Exception as e:
            logger.warning(f"Elo prediction failed: {e}")
        
        # Get surface specialist prediction (simplified implementation)
        try:
            surface_pred = self._surface_specialist_predict(fixture_data)
            if self.validate_prediction(surface_pred):
                predictions['surface_specialist'] = surface_pred
                valid_models.append('surface_specialist')
        except Exception as e:
            logger.warning(f"Surface specialist prediction failed: {e}")
        
        # TODO: Get ML model prediction when implemented
        
        if not predictions:
            logger.warning("No valid model predictions, returning uniform probabilities")
            return {'player1': 0.5, 'player2': 0.5}
        
        # Calculate ensemble prediction
        ensemble_pred = self._combine_predictions(predictions, valid_models, fixture_data)
        
        # Validate and normalize
        ensemble_pred = self.normalize_probabilities(ensemble_pred)
        
        if not self.validate_prediction(ensemble_pred):
            logger.warning("Invalid ensemble prediction, returning uniform probabilities")
            return {'player1': 0.5, 'player2': 0.5}
        
        return ensemble_pred
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """Update all component models."""
        # Update Elo model
        try:
            self.elo_model.update_ratings(match_result)
        except Exception as e:
            logger.warning(f"Elo model update failed: {e}")
        
        # Update performance tracking
        self._update_ensemble_performance(match_result)
    
    def _surface_specialist_predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Surface specialist prediction based on surface-specific performance.
        Simplified implementation - would be more sophisticated in practice.
        """
        player1_id = fixture_data.get('player1_id')
        player2_id = fixture_data.get('player2_id')
        surface = fixture_data.get('surface', 'hard').lower()
        
        if not player1_id or not player2_id:
            return {'player1': 0.5, 'player2': 0.5}
        
        # Get base Elo ratings for surface
        player1_rating = self.elo_model.get_player_rating(player1_id, surface)
        player2_rating = self.elo_model.get_player_rating(player2_id, surface)
        
        # Apply surface-specific adjustments
        surface_factor = self.surface_factors.get(surface, 1.0)
        
        # Calculate rating difference with surface adjustment
        rating_diff = (player1_rating - player2_rating) * surface_factor
        
        # Convert to probability
        player1_prob = 1 / (1 + 10 ** (-rating_diff / 400))
        player2_prob = 1 - player1_prob
        
        return {'player1': player1_prob, 'player2': player2_prob}
    
    def _combine_predictions(self, predictions: Dict[str, Dict[str, float]], 
                           valid_models: List[str], 
                           fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """Combine predictions with surface-aware weighting."""
        surface = fixture_data.get('surface', 'hard').lower()
        
        # Adjust weights based on surface
        adjusted_weights = self._get_surface_adjusted_weights(surface, valid_models)
        
        # Combine predictions
        outcomes = ['player1', 'player2']
        ensemble_pred = {}
        
        for outcome in outcomes:
            weighted_prob = 0.0
            
            for model in valid_models:
                model_pred = predictions[model]
                model_prob = model_pred.get(outcome, 0.0)
                weight = adjusted_weights[model]
                weighted_prob += weight * model_prob
            
            ensemble_pred[outcome] = weighted_prob
        
        return ensemble_pred
    
    def _get_surface_adjusted_weights(self, surface: str, valid_models: List[str]) -> Dict[str, float]:
        """Get surface-adjusted weights for models."""
        adjusted_weights = {}
        
        for model in valid_models:
            base_weight = self.weights.get(model, 0.0)
            
            # Adjust weight based on surface and model type
            if model == 'surface_specialist':
                # Surface specialist gets more weight on clay and grass
                if surface in ['clay', 'grass']:
                    adjustment = 1.2
                else:
                    adjustment = 0.8
            elif model == 'elo':
                # Elo is more reliable on hard courts
                if surface == 'hard':
                    adjustment = 1.1
                else:
                    adjustment = 0.95
            else:
                adjustment = 1.0
            
            adjusted_weights[model] = base_weight * adjustment
        
        # Normalize weights
        total_weight = sum(adjusted_weights.values())
        if total_weight > 0:
            adjusted_weights = {k: v / total_weight for k, v in adjusted_weights.items()}
        
        return adjusted_weights
    
    def _update_ensemble_performance(self, match_result: Dict[str, Any]) -> None:
        """Update performance tracking."""
        winner_id = match_result.get('winner_id')
        player1_id = match_result.get('player1_id')
        player2_id = match_result.get('player2_id')
        
        if not all([winner_id, player1_id, player2_id]):
            return
        
        actual_outcome = 'player1' if winner_id == player1_id else 'player2'
        
        # Create fixture data for prediction
        fixture_data = {
            'player1_id': player1_id,
            'player2_id': player2_id,
            'surface': match_result.get('surface', 'hard')
        }
        
        # Update Elo model performance
        try:
            elo_pred = self.elo_model.predict(fixture_data)
            self._update_model_performance('elo', elo_pred, actual_outcome)
        except Exception as e:
            logger.warning(f"Failed to update Elo performance: {e}")
        
        # Update surface specialist performance
        try:
            surface_pred = self._surface_specialist_predict(fixture_data)
            self._update_model_performance('surface_specialist', surface_pred, actual_outcome)
        except Exception as e:
            logger.warning(f"Failed to update surface specialist performance: {e}")
    
    def _update_model_performance(self, model_name: str, prediction: Dict[str, float], 
                                actual_outcome: str) -> None:
        """Update performance metrics for a specific model."""
        if model_name not in self.model_performance:
            return
        
        perf = self.model_performance[model_name]
        perf['predictions'] += 1
        
        # Check if prediction was correct
        predicted_outcome = max(prediction.keys(), key=lambda k: prediction[k])
        if predicted_outcome == actual_outcome:
            perf['correct'] += 1
        
        # Update log loss
        actual_prob = prediction.get(actual_outcome, 1e-10)
        perf['log_loss'] += -np.log(actual_prob + 1e-10)
    
    def get_surface_performance(self, surface: str) -> Dict[str, Any]:
        """Get performance metrics for specific surface."""
        # This would track surface-specific performance in a real implementation
        return {
            'surface': surface,
            'matches_predicted': 0,
            'accuracy': 0.0,
            'avg_confidence': 0.0
        }
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get ensemble model state for saving."""
        state = {
            'weights': self.weights,
            'model_performance': self.model_performance,
            'surface_factors': self.surface_factors
        }
        
        # Add component model states
        try:
            state['elo_model_state'] = self.elo_model._get_model_state()
        except Exception as e:
            logger.warning(f"Failed to get Elo model state: {e}")
        
        return state
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set ensemble model state from loading."""
        self.weights = state.get('weights', self.weights)
        self.model_performance = state.get('model_performance', self.model_performance)
        self.surface_factors = state.get('surface_factors', self.surface_factors)
        
        # Restore component model states
        if 'elo_model_state' in state:
            try:
                self.elo_model._set_model_state(state['elo_model_state'])
            except Exception as e:
                logger.warning(f"Failed to set Elo model state: {e}")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for tennis ensemble."""
        importance = {}
        
        # Get Elo model importance
        try:
            elo_importance = self.elo_model.get_feature_importance()
            elo_weight = self.weights.get('elo', 0.0)
            
            for feature, imp in elo_importance.items():
                importance[f"elo_{feature}"] = imp * elo_weight
        except Exception as e:
            logger.warning(f"Failed to get Elo feature importance: {e}")
        
        # Add ensemble-specific features
        importance['surface_specialization'] = 0.2
        importance['ensemble_weighting'] = 0.1
        
        return importance
