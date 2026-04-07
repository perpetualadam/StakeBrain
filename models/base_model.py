"""
Base model class for StakeBrain predictive models.
Provides common interface and functionality for all sport-specific models.
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pickle
import json

logger = logging.getLogger(__name__)


class BaseModel(ABC):
    """Abstract base class for all predictive models."""
    
    def __init__(self, config: Dict[str, Any], sport: str):
        """
        Initialize base model.
        
        Args:
            config: Configuration dictionary
            sport: Sport name (soccer, tennis, greyhound)
        """
        self.config = config
        self.sport = sport
        self.model_config = config.get('models', {}).get(sport, {})
        
        # Model parameters
        self.is_trained = False
        self.last_training_date = None
        self.model_version = "1.0"
        
        # Performance tracking
        self.predictions_made = 0
        self.correct_predictions = 0
        self.total_log_loss = 0.0
        
        logger.info(f"Initialized {self.__class__.__name__} for {sport}")
    
    @abstractmethod
    def train(self, training_data: pd.DataFrame) -> None:
        """
        Train the model on historical data.
        
        Args:
            training_data: Historical match data with results
        """
        pass
    
    @abstractmethod
    def predict(self, fixture_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Make prediction for a fixture.
        
        Args:
            fixture_data: Fixture information
            
        Returns:
            Dictionary with outcome probabilities
        """
        pass
    
    @abstractmethod
    def update_ratings(self, match_result: Dict[str, Any]) -> None:
        """
        Update model parameters based on match result.
        
        Args:
            match_result: Match result data
        """
        pass
    
    def validate_prediction(self, prediction: Dict[str, float]) -> bool:
        """
        Validate that prediction probabilities are valid.
        
        Args:
            prediction: Prediction dictionary
            
        Returns:
            True if valid
        """
        if not prediction:
            return False
        
        # Check probabilities sum to approximately 1
        total_prob = sum(prediction.values())
        if not (0.95 <= total_prob <= 1.05):
            logger.warning(f"Probabilities sum to {total_prob:.3f}, not ~1.0")
            return False
        
        # Check all probabilities are positive
        for outcome, prob in prediction.items():
            if prob < 0 or prob > 1:
                logger.warning(f"Invalid probability for {outcome}: {prob}")
                return False
        
        return True
    
    def normalize_probabilities(self, prediction: Dict[str, float]) -> Dict[str, float]:
        """
        Normalize probabilities to sum to 1.0.
        
        Args:
            prediction: Raw prediction dictionary
            
        Returns:
            Normalized prediction dictionary
        """
        total = sum(prediction.values())
        if total == 0:
            return prediction
        
        return {outcome: prob / total for outcome, prob in prediction.items()}
    
    def calculate_confidence(self, prediction: Dict[str, float]) -> float:
        """
        Calculate confidence score for prediction.
        
        Args:
            prediction: Prediction dictionary
            
        Returns:
            Confidence score between 0 and 1
        """
        # Use entropy-based confidence
        # Lower entropy = higher confidence
        probs = list(prediction.values())
        entropy = -sum(p * np.log2(p + 1e-10) for p in probs if p > 0)
        max_entropy = np.log2(len(probs))
        
        # Convert to confidence (1 - normalized_entropy)
        confidence = 1 - (entropy / max_entropy)
        return max(0.0, min(1.0, confidence))
    
    def update_performance(self, prediction: Dict[str, float], actual_outcome: str) -> None:
        """
        Update model performance metrics.
        
        Args:
            prediction: Model prediction
            actual_outcome: Actual match outcome
        """
        self.predictions_made += 1
        
        # Check if prediction was correct (highest probability outcome)
        predicted_outcome = max(prediction.keys(), key=lambda k: prediction[k])
        if predicted_outcome == actual_outcome:
            self.correct_predictions += 1
        
        # Update log loss
        actual_prob = prediction.get(actual_outcome, 1e-10)
        self.total_log_loss += -np.log(actual_prob + 1e-10)
        
        logger.debug(f"Performance updated: {self.correct_predictions}/{self.predictions_made} correct")
    
    def get_performance_metrics(self) -> Dict[str, float]:
        """
        Get model performance metrics.
        
        Returns:
            Dictionary with performance metrics
        """
        if self.predictions_made == 0:
            return {
                'accuracy': 0.0,
                'log_loss': 0.0,
                'predictions_made': 0
            }
        
        accuracy = self.correct_predictions / self.predictions_made
        avg_log_loss = self.total_log_loss / self.predictions_made
        
        return {
            'accuracy': accuracy,
            'log_loss': avg_log_loss,
            'predictions_made': self.predictions_made,
            'model_version': self.model_version,
            'last_training_date': self.last_training_date
        }
    
    def save_model(self, filepath: str) -> None:
        """
        Save model to file.
        
        Args:
            filepath: Path to save model
        """
        try:
            model_data = {
                'sport': self.sport,
                'model_version': self.model_version,
                'is_trained': self.is_trained,
                'last_training_date': self.last_training_date,
                'predictions_made': self.predictions_made,
                'correct_predictions': self.correct_predictions,
                'total_log_loss': self.total_log_loss,
                'model_state': self._get_model_state()
            }
            
            with open(filepath, 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info(f"Model saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
    
    def load_model(self, filepath: str) -> None:
        """
        Load model from file.
        
        Args:
            filepath: Path to load model from
        """
        try:
            with open(filepath, 'rb') as f:
                model_data = pickle.load(f)
            
            self.sport = model_data['sport']
            self.model_version = model_data['model_version']
            self.is_trained = model_data['is_trained']
            self.last_training_date = model_data['last_training_date']
            self.predictions_made = model_data['predictions_made']
            self.correct_predictions = model_data['correct_predictions']
            self.total_log_loss = model_data['total_log_loss']
            
            self._set_model_state(model_data['model_state'])
            
            logger.info(f"Model loaded from {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
    
    @abstractmethod
    def _get_model_state(self) -> Dict[str, Any]:
        """
        Get model-specific state for saving.
        
        Returns:
            Model state dictionary
        """
        pass
    
    @abstractmethod
    def _set_model_state(self, state: Dict[str, Any]) -> None:
        """
        Set model-specific state from loading.
        
        Args:
            state: Model state dictionary
        """
        pass
    
    def needs_retraining(self, days_threshold: int = 7) -> bool:
        """
        Check if model needs retraining.
        
        Args:
            days_threshold: Days since last training to trigger retraining
            
        Returns:
            True if retraining is needed
        """
        if not self.is_trained:
            return True
        
        if not self.last_training_date:
            return True
        
        days_since_training = (datetime.now() - self.last_training_date).days
        return days_since_training >= days_threshold
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance scores.
        
        Returns:
            Dictionary with feature importance scores
        """
        # Default implementation - override in subclasses
        return {}
    
    def explain_prediction(self, fixture_data: Dict[str, Any], 
                          prediction: Dict[str, float]) -> Dict[str, Any]:
        """
        Explain how prediction was made.
        
        Args:
            fixture_data: Fixture information
            prediction: Model prediction
            
        Returns:
            Explanation dictionary
        """
        return {
            'model_type': self.__class__.__name__,
            'sport': self.sport,
            'prediction': prediction,
            'confidence': self.calculate_confidence(prediction),
            'feature_importance': self.get_feature_importance(),
            'model_performance': self.get_performance_metrics()
        }
