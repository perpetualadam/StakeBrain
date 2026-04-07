"""
Soccer ensemble model combining multiple prediction methods.
Combines Poisson, Elo, and machine learning models with weighted averaging.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from models.base_model import BaseModel
from models.soccer.poisson_model import DixonColesModel

logger = logging.getLogger(__name__)


class SoccerEnsemble(BaseModel):
    """Ensemble model for soccer predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Soccer ensemble model."""
        super().__init__(config, 'soccer')
        
        # Component models
        self.poisson_model = DixonColesModel(config)
        
        # Model weights (from config)
        model_weights = self.model_config.get('weights', {})
        self.weights = {
            'poisson': model_weights.get('poisson', 0.4),
            'xg': model_weights.get('xg', 0.3),  # Expected goals model (placeholder)
            'elo': model_weights.get('elo', 0.3)  # Elo model (placeholder)
        }
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        if total_weight > 0:
            self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        # Performance tracking for each model
        self.model_performance = {
            'poisson': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'xg': {'predictions': 0, 'correct': 0, 'log_loss': 0.0},
            'elo': {'predictions': 0, 'correct': 0, 'log_loss': 0.0}
        }
        
        # Dynamic weight adjustment
        self.adaptive_weights = True
        self.weight_adjustment_factor = 0.1
        
        logger.info(f"Soccer ensemble initialized with weights: {self.weights}")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train all component models.
        
        Args:
            training_data: Historical match data
        """
        logger.info("Training soccer ensemble models...")
        
        # Train Poisson model
        try:
            self.poisson_model.train(training_data)
            logger.info("Poisson model training completed")
        except Exception as e:
            logger.error(f"Poisson model training failed: {e}")
        
        # TODO: Train other models when implemented
        # self.xg_model.train(training_data)
        # self.elo_model.train(training_data)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("Soccer ensemble training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Make ensemble prediction combining all models.
        
        Args:
            fixture_data: Fixture information
            
        Returns:
            Dictionary with ensemble probabilities
        """
        if not self.is_trained:
            logger.warning("Ensemble not trained, returning uniform probabilities")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        predictions = {}
        valid_models = []
        
        # Get Poisson prediction
        try:
            poisson_pred = self.poisson_model.predict(fixture_data)
            if self.validate_prediction(poisson_pred):
                predictions['poisson'] = poisson_pred
                valid_models.append('poisson')
        except Exception as e:
            logger.warning(f"Poisson prediction failed: {e}")
        
        # TODO: Get other model predictions when implemented
        # try:
        #     xg_pred = self.xg_model.predict(fixture_data)
        #     if self.validate_prediction(xg_pred):
        #         predictions['xg'] = xg_pred
        #         valid_models.append('xg')
        # except Exception as e:
        #     logger.warning(f"XG prediction failed: {e}")
        
        # try:
        #     elo_pred = self.elo_model.predict(fixture_data)
        #     if self.validate_prediction(elo_pred):
        #         predictions['elo'] = elo_pred
        #         valid_models.append('elo')
        # except Exception as e:
        #     logger.warning(f"Elo prediction failed: {e}")
        
        if not predictions:
            logger.warning("No valid model predictions, returning uniform probabilities")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        # Calculate ensemble prediction
        ensemble_pred = self._combine_predictions(predictions, valid_models)
        
        # Validate and normalize
        ensemble_pred = self.normalize_probabilities(ensemble_pred)
        
        if not self.validate_prediction(ensemble_pred):
            logger.warning("Invalid ensemble prediction, returning uniform probabilities")
            return {'home': 0.33, 'draw': 0.34, 'away': 0.33}
        
        return ensemble_pred
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update all component models and ensemble weights.
        
        Args:
            match_result: Match result data
        """
        # Update component models
        try:
            self.poisson_model.update_ratings(match_result)
        except Exception as e:
            logger.warning(f"Poisson model update failed: {e}")
        
        # TODO: Update other models when implemented
        # self.xg_model.update_ratings(match_result)
        # self.elo_model.update_ratings(match_result)
        
        # Update ensemble performance tracking
        self._update_ensemble_performance(match_result)
        
        # Adjust weights based on recent performance
        if self.adaptive_weights:
            self._adjust_weights()
    
    def _combine_predictions(self, predictions: Dict[str, Dict[str, float]], 
                           valid_models: List[str]) -> Dict[str, float]:
        """
        Combine predictions from multiple models using weighted averaging.
        
        Args:
            predictions: Dictionary of model predictions
            valid_models: List of models with valid predictions
            
        Returns:
            Combined prediction dictionary
        """
        # Get current weights for valid models
        current_weights = {}
        total_weight = 0.0
        
        for model in valid_models:
            weight = self.weights.get(model, 0.0)
            current_weights[model] = weight
            total_weight += weight
        
        # Normalize weights for valid models
        if total_weight > 0:
            current_weights = {k: v / total_weight for k, v in current_weights.items()}
        else:
            # Equal weights if no configured weights
            equal_weight = 1.0 / len(valid_models)
            current_weights = {model: equal_weight for model in valid_models}
        
        # Combine predictions
        outcomes = ['home', 'draw', 'away']
        ensemble_pred = {}
        
        for outcome in outcomes:
            weighted_prob = 0.0
            
            for model in valid_models:
                model_pred = predictions[model]
                model_prob = model_pred.get(outcome, 0.0)
                weight = current_weights[model]
                weighted_prob += weight * model_prob
            
            ensemble_pred[outcome] = weighted_prob
        
        return ensemble_pred
    
    def _update_ensemble_performance(self, match_result: Dict[str, Any]) -> None:
        """Update performance tracking for ensemble and component models."""
        actual_outcome = self._determine_actual_outcome(match_result)
        
        if not actual_outcome:
            return
        
        # Create fixture data for prediction
        fixture_data = {
            'home_team_id': match_result.get('home_team_id'),
            'away_team_id': match_result.get('away_team_id')
        }
        
        # Update Poisson model performance
        try:
            poisson_pred = self.poisson_model.predict(fixture_data)
            self._update_model_performance('poisson', poisson_pred, actual_outcome)
        except Exception as e:
            logger.warning(f"Failed to update Poisson performance: {e}")
        
        # TODO: Update other model performances when implemented
    
    def _update_model_performance(self, model_name: str, prediction: Dict[str, float], 
                                actual_outcome: str) -> None:
        """Update performance metrics for a specific model."""
        if model_name not in self.model_performance:
            return
        
        perf = self.model_performance[model_name]
        perf['predictions'] += 1
        
        # Check if prediction was correct (highest probability outcome)
        predicted_outcome = max(prediction.keys(), key=lambda k: prediction[k])
        if predicted_outcome == actual_outcome:
            perf['correct'] += 1
        
        # Update log loss
        actual_prob = prediction.get(actual_outcome, 1e-10)
        perf['log_loss'] += -np.log(actual_prob + 1e-10)
    
    def _determine_actual_outcome(self, match_result: Dict[str, Any]) -> Optional[str]:
        """Determine actual match outcome from result."""
        home_goals = match_result.get('home_goals')
        away_goals = match_result.get('away_goals')
        
        if home_goals is None or away_goals is None:
            return None
        
        if home_goals > away_goals:
            return 'home'
        elif away_goals > home_goals:
            return 'away'
        else:
            return 'draw'
    
    def _adjust_weights(self) -> None:
        """Adjust model weights based on recent performance."""
        if not self.adaptive_weights:
            return
        
        # Calculate accuracy for each model
        model_accuracies = {}
        
        for model_name, perf in self.model_performance.items():
            if perf['predictions'] > 0:
                accuracy = perf['correct'] / perf['predictions']
                model_accuracies[model_name] = accuracy
        
        if len(model_accuracies) < 2:
            return  # Need at least 2 models to adjust weights
        
        # Calculate relative performance
        avg_accuracy = np.mean(list(model_accuracies.values()))
        
        for model_name in self.weights.keys():
            if model_name in model_accuracies:
                accuracy = model_accuracies[model_name]
                relative_performance = accuracy - avg_accuracy
                
                # Adjust weight
                weight_adjustment = relative_performance * self.weight_adjustment_factor
                new_weight = self.weights[model_name] + weight_adjustment
                self.weights[model_name] = max(0.1, min(0.8, new_weight))
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        if total_weight > 0:
            self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        logger.debug(f"Adjusted ensemble weights: {self.weights}")
    
    def get_model_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary for all models."""
        summary = {}
        
        for model_name, perf in self.model_performance.items():
            if perf['predictions'] > 0:
                accuracy = perf['correct'] / perf['predictions']
                avg_log_loss = perf['log_loss'] / perf['predictions']
                
                summary[model_name] = {
                    'accuracy': accuracy,
                    'log_loss': avg_log_loss,
                    'predictions': perf['predictions'],
                    'weight': self.weights.get(model_name, 0.0)
                }
            else:
                summary[model_name] = {
                    'accuracy': 0.0,
                    'log_loss': 0.0,
                    'predictions': 0,
                    'weight': self.weights.get(model_name, 0.0)
                }
        
        return summary
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get ensemble model state for saving."""
        state = {
            'weights': self.weights,
            'model_performance': self.model_performance,
            'adaptive_weights': self.adaptive_weights
        }
        
        # Add component model states
        try:
            state['poisson_model_state'] = self.poisson_model._get_model_state()
        except Exception as e:
            logger.warning(f"Failed to get Poisson model state: {e}")
        
        return state
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set ensemble model state from loading."""
        self.weights = state.get('weights', self.weights)
        self.model_performance = state.get('model_performance', self.model_performance)
        self.adaptive_weights = state.get('adaptive_weights', True)
        
        # Restore component model states
        if 'poisson_model_state' in state:
            try:
                self.poisson_model._set_model_state(state['poisson_model_state'])
            except Exception as e:
                logger.warning(f"Failed to set Poisson model state: {e}")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance for ensemble model."""
        # Combine feature importance from component models weighted by their ensemble weights
        importance = {}
        
        try:
            poisson_importance = self.poisson_model.get_feature_importance()
            poisson_weight = self.weights.get('poisson', 0.0)
            
            for feature, imp in poisson_importance.items():
                importance[f"poisson_{feature}"] = imp * poisson_weight
        except Exception as e:
            logger.warning(f"Failed to get Poisson feature importance: {e}")
        
        # Add ensemble-specific features
        importance['ensemble_weight_adaptation'] = 0.1
        importance['model_combination'] = 0.1
        
        return importance
    
    def explain_prediction(self, fixture_data: Dict[str, Any], 
                          prediction: Dict[str, float]) -> Dict[str, Any]:
        """Explain ensemble prediction with component model contributions."""
        explanation = super().explain_prediction(fixture_data, prediction)
        
        # Add component model predictions
        component_predictions = {}
        
        try:
            poisson_pred = self.poisson_model.predict(fixture_data)
            component_predictions['poisson'] = {
                'prediction': poisson_pred,
                'weight': self.weights.get('poisson', 0.0),
                'confidence': self.poisson_model.calculate_confidence(poisson_pred)
            }
        except Exception as e:
            logger.warning(f"Failed to get Poisson explanation: {e}")
        
        explanation['component_models'] = component_predictions
        explanation['ensemble_weights'] = self.weights
        explanation['model_performance'] = self.get_model_performance_summary()
        
        return explanation
