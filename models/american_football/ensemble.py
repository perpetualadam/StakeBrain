"""
American Football ensemble model combining multiple prediction approaches.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime

from models.base_model import BaseModel
from models.american_football.elo_model import AmericanFootballEloModel

logger = logging.getLogger(__name__)


class AmericanFootballEnsemble(BaseModel):
    """Ensemble model for American football predictions."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize American Football ensemble model.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config, 'american_football')
        
        # Initialize component models
        self.elo_model = AmericanFootballEloModel(config)
        
        # Model weights (can be adjusted based on performance)
        self.model_weights = {
            'elo': 1.0  # Only Elo model for now, can add more models later
        }
        
        # Normalize weights
        total_weight = sum(self.model_weights.values())
        self.model_weights = {k: v/total_weight for k, v in self.model_weights.items()}
        
        logger.info("Initialized American Football Ensemble Model")
    
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train all component models.
        
        Args:
            training_data: Historical match data
        """
        logger.info(f"Training American Football ensemble on {len(training_data)} matches")
        
        # Train Elo model
        self.elo_model.train(training_data)
        
        self.is_trained = True
        self.last_training_date = datetime.now()
        
        logger.info("American Football ensemble training completed")
    
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Generate ensemble prediction.
        
        Args:
            fixture_data: Fixture information
            
        Returns:
            Dictionary with outcome probabilities
        """
        if not self.is_trained:
            logger.warning("Ensemble not trained, returning uniform probabilities")
            return {'home': 0.50, 'away': 0.50}
        
        # Get predictions from component models
        predictions = {}
        
        # Elo model prediction
        if self.elo_model.is_trained:
            predictions['elo'] = self.elo_model.predict(fixture_data)
        
        if not predictions:
            logger.warning("No component models available for prediction")
            return {'home': 0.50, 'away': 0.50}
        
        # Combine predictions using weighted average
        ensemble_prediction = self._combine_predictions(predictions)
        
        logger.debug(f"Ensemble prediction: {ensemble_prediction}")
        
        return ensemble_prediction
    
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update all component models with match result.
        
        Args:
            match_result: Match result data
        """
        # Update Elo model
        if self.elo_model.is_trained:
            self.elo_model.update_ratings(match_result)
    
    def _combine_predictions(self, predictions: Dict[str, Dict[str, float]]) -> Dict[str, float]:
        """
        Combine predictions from multiple models using weighted average.
        
        Args:
            predictions: Dictionary of model predictions
            
        Returns:
            Combined prediction
        """
        combined = {'home': 0.0, 'away': 0.0}
        total_weight = 0.0
        
        for model_name, prediction in predictions.items():
            weight = self.model_weights.get(model_name, 0.0)
            if weight > 0:
                for outcome in combined.keys():
                    if outcome in prediction:
                        combined[outcome] += weight * prediction[outcome]
                total_weight += weight
        
        # Normalize if needed
        if total_weight > 0:
            for outcome in combined.keys():
                combined[outcome] /= total_weight
        
        # Ensure probabilities sum to 1
        total_prob = sum(combined.values())
        if total_prob > 0:
            combined = {k: v/total_prob for k, v in combined.items()}
        
        return combined
    
    def _get_model_state(self) -> Dict[str, Any]:
        """Get ensemble model state for saving."""
        return {
            'elo_model_state': self.elo_model._get_model_state() if self.elo_model.is_trained else None,
            'model_weights': self.model_weights
        }
    
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """Set ensemble model state from loaded data."""
        self.model_weights = state.get('model_weights', {'elo': 1.0})
        
        # Restore Elo model state
        elo_state = state.get('elo_model_state')
        if elo_state:
            self.elo_model._set_model_state(elo_state)
            self.elo_model.is_trained = True
    
    def get_model_performance(self) -> Dict[str, Any]:
        """Get performance metrics for all component models."""
        performance = {}
        
        # Elo model performance
        if self.elo_model.is_trained and self.elo_model.match_predictions:
            predictions = self.elo_model.match_predictions
            correct = sum(1 for p in predictions if p['correct'])
            total = len(predictions)
            
            performance['elo'] = {
                'accuracy': correct / total if total > 0 else 0,
                'total_predictions': total,
                'correct_predictions': correct
            }
        
        # Ensemble performance
        if self.predictions_made > 0:
            performance['ensemble'] = {
                'accuracy': self.correct_predictions / self.predictions_made,
                'total_predictions': self.predictions_made,
                'correct_predictions': self.correct_predictions,
                'log_loss': self.total_log_loss / self.predictions_made
            }
        
        return performance
    
    def get_team_strength_report(self) -> pd.DataFrame:
        """Get team strength report from Elo model."""
        if self.elo_model.is_trained:
            return self.elo_model.get_team_strength_report()
        return pd.DataFrame()
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the ensemble model."""
        return {
            'model_type': 'American Football Ensemble',
            'component_models': list(self.model_weights.keys()),
            'model_weights': self.model_weights,
            'is_trained': self.is_trained,
            'last_training_date': self.last_training_date,
            'total_teams': len(self.elo_model.team_ratings) if self.elo_model.is_trained else 0
        }
