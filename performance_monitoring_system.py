#!/usr/bin/env python3
"""
Performance Monitoring System for StakeBrain.

This module implements comprehensive performance tracking for basketball and American football
prediction models, including accuracy metrics, prediction validation, and performance analytics.
"""

import sys
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np
from dataclasses import dataclass

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from config.settings import load_config
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ModelPerformanceMetrics:
    """Data class for model performance metrics."""
    model_name: str
    sport: str
    total_predictions: int
    correct_predictions: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    log_loss: float
    brier_score: float
    roi: float
    profit_loss: float
    confidence_calibration: float
    prediction_period_days: int
    last_updated: str

class PerformanceMonitoringSystem:
    """Comprehensive performance monitoring system for prediction models."""
    
    def __init__(self, db_path: str = "data/stakebrain_production.db"):
        """Initialize the performance monitoring system."""
        self.config = load_config()
        self.db = StakeBrainDB(db_path)
        self.sports_config = {
            'basketball': {
                'model_names': ['BasketballEnsemble', 'BasketballEloModel'],
                'sport_id': 4,
                'result_mapping': {'home_win': 'home', 'away_win': 'away'}
            },
            'american_football': {
                'model_names': ['AmericanFootballEnsemble', 'AmericanFootballEloModel'],
                'sport_id': 5,
                'result_mapping': {'home_win': 'home', 'away_win': 'away'}
            }
        }
        
    def calculate_model_accuracy(self, sport: str, model_name: str, days: int = 30) -> ModelPerformanceMetrics:
        """Calculate comprehensive accuracy metrics for a specific model."""
        try:
            sport_config = self.sports_config.get(sport)
            if not sport_config:
                raise ValueError(f"Sport {sport} not configured for monitoring")
            
            # Get predictions with actual results
            query = """
                SELECT 
                    p.fixture_id,
                    p.model_name,
                    p.selection,
                    p.probability,
                    p.confidence,
                    p.created_at,
                    f.result,
                    f.status,
                    f.start_time
                FROM predictions p
                JOIN fixtures f ON p.fixture_id = f.id
                JOIN sports s ON f.sport_id = s.id
                WHERE s.name = ?
                AND p.model_name = ?
                AND f.status = 'finished'
                AND p.created_at >= datetime('now', '-{} days')
                AND p.probability IS NOT NULL
                ORDER BY p.created_at DESC
            """.format(days)
            
            cursor = self.db.connection.execute(query, (sport, model_name))
            predictions_data = cursor.fetchall()
            
            if not predictions_data:
                logger.warning(f"No finished predictions found for {model_name} in {sport}")
                return self._create_empty_metrics(model_name, sport, days)
            
            # Convert to DataFrame for easier analysis
            df = pd.DataFrame(predictions_data, columns=[
                'fixture_id', 'model_name', 'selection', 'probability', 
                'confidence', 'created_at', 'result', 'status', 'start_time'
            ])
            
            # Calculate accuracy metrics
            accuracy_metrics = self._calculate_accuracy_metrics(df, sport_config)
            
            # Calculate financial metrics
            financial_metrics = self._calculate_financial_metrics(df, sport)
            
            # Calculate calibration metrics
            calibration_metrics = self._calculate_calibration_metrics(df)
            
            # Combine all metrics
            metrics = ModelPerformanceMetrics(
                model_name=model_name,
                sport=sport,
                total_predictions=len(df),
                correct_predictions=accuracy_metrics['correct'],
                accuracy=accuracy_metrics['accuracy'],
                precision=accuracy_metrics['precision'],
                recall=accuracy_metrics['recall'],
                f1_score=accuracy_metrics['f1_score'],
                log_loss=calibration_metrics['log_loss'],
                brier_score=calibration_metrics['brier_score'],
                roi=financial_metrics['roi'],
                profit_loss=financial_metrics['profit_loss'],
                confidence_calibration=calibration_metrics['calibration'],
                prediction_period_days=days,
                last_updated=datetime.now().isoformat()
            )
            
            # Store metrics in database
            self._store_performance_metrics(metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating model accuracy for {model_name}: {e}")
            return self._create_empty_metrics(model_name, sport, days)
    
    def _calculate_accuracy_metrics(self, df: pd.DataFrame, sport_config: Dict) -> Dict[str, float]:
        """Calculate basic accuracy metrics."""
        result_mapping = sport_config['result_mapping']
        
        # Map actual results to predictions
        df['predicted_outcome'] = df['selection']
        df['actual_outcome'] = df['result'].map(result_mapping)
        
        # Filter out draws or unmapped results
        valid_predictions = df[df['actual_outcome'].notna()]
        
        if len(valid_predictions) == 0:
            return {'correct': 0, 'accuracy': 0.0, 'precision': 0.0, 'recall': 0.0, 'f1_score': 0.0}
        
        # Calculate basic accuracy
        correct_predictions = (valid_predictions['predicted_outcome'] == valid_predictions['actual_outcome']).sum()
        accuracy = correct_predictions / len(valid_predictions)
        
        # Calculate precision, recall, F1 for home predictions
        home_predictions = valid_predictions[valid_predictions['predicted_outcome'] == 'home']
        home_actual = valid_predictions[valid_predictions['actual_outcome'] == 'home']
        
        if len(home_predictions) > 0:
            true_positives = len(home_predictions[home_predictions['actual_outcome'] == 'home'])
            precision = true_positives / len(home_predictions)
        else:
            precision = 0.0
        
        if len(home_actual) > 0:
            recall = true_positives / len(home_actual) if len(home_predictions) > 0 else 0.0
        else:
            recall = 0.0
        
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            'correct': correct_predictions,
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score
        }
    
    def _calculate_financial_metrics(self, df: pd.DataFrame, sport: str) -> Dict[str, float]:
        """Calculate financial performance metrics."""
        try:
            # Get betting data for these predictions
            fixture_ids = df['fixture_id'].unique()
            placeholders = ','.join(['?'] * len(fixture_ids))
            
            query = f"""
                SELECT fixture_id, stake, potential_return, result, profit_loss
                FROM bets
                WHERE fixture_id IN ({placeholders})
                AND result IS NOT NULL
            """
            
            cursor = self.db.connection.execute(query, fixture_ids)
            bets_data = cursor.fetchall()
            
            if not bets_data:
                return {'roi': 0.0, 'profit_loss': 0.0}
            
            bets_df = pd.DataFrame(bets_data, columns=['fixture_id', 'stake', 'potential_return', 'result', 'profit_loss'])
            
            total_stake = bets_df['stake'].sum()
            total_profit_loss = bets_df['profit_loss'].sum()
            roi = (total_profit_loss / total_stake * 100) if total_stake > 0 else 0.0
            
            return {
                'roi': roi,
                'profit_loss': total_profit_loss
            }
            
        except Exception as e:
            logger.error(f"Error calculating financial metrics: {e}")
            return {'roi': 0.0, 'profit_loss': 0.0}
    
    def _calculate_calibration_metrics(self, df: pd.DataFrame) -> Dict[str, float]:
        """Calculate prediction calibration metrics."""
        try:
            # Convert predictions to binary outcomes
            df['predicted_prob'] = df['probability']
            df['actual_binary'] = (df['selection'] == df['result'].map({'home_win': 'home', 'away_win': 'away'})).astype(int)
            
            valid_data = df[df['actual_binary'].notna()]
            
            if len(valid_data) == 0:
                return {'log_loss': 1.0, 'brier_score': 0.5, 'calibration': 0.0}
            
            # Calculate log loss
            predicted_probs = valid_data['predicted_prob'].clip(0.001, 0.999)  # Avoid log(0)
            actual_outcomes = valid_data['actual_binary']
            log_loss = -np.mean(actual_outcomes * np.log(predicted_probs) + (1 - actual_outcomes) * np.log(1 - predicted_probs))
            
            # Calculate Brier score
            brier_score = np.mean((predicted_probs - actual_outcomes) ** 2)
            
            # Calculate calibration (simplified)
            # Group predictions into bins and check if predicted probability matches actual frequency
            bins = np.linspace(0, 1, 11)
            bin_indices = np.digitize(predicted_probs, bins) - 1
            calibration_error = 0.0
            
            for i in range(len(bins) - 1):
                bin_mask = bin_indices == i
                if bin_mask.sum() > 0:
                    bin_accuracy = actual_outcomes[bin_mask].mean()
                    bin_confidence = predicted_probs[bin_mask].mean()
                    calibration_error += abs(bin_accuracy - bin_confidence) * bin_mask.sum()
            
            calibration = 1.0 - (calibration_error / len(valid_data))
            
            return {
                'log_loss': log_loss,
                'brier_score': brier_score,
                'calibration': max(0.0, calibration)
            }
            
        except Exception as e:
            logger.error(f"Error calculating calibration metrics: {e}")
            return {'log_loss': 1.0, 'brier_score': 0.5, 'calibration': 0.0}
    
    def _store_performance_metrics(self, metrics: ModelPerformanceMetrics):
        """Store performance metrics in database."""
        try:
            # Create performance_monitoring table if it doesn't exist
            self.db.connection.execute("""
                CREATE TABLE IF NOT EXISTS performance_monitoring (
                    id INTEGER PRIMARY KEY,
                    model_name TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    total_predictions INTEGER,
                    correct_predictions INTEGER,
                    accuracy REAL,
                    precision_score REAL,
                    recall_score REAL,
                    f1_score REAL,
                    log_loss REAL,
                    brier_score REAL,
                    roi REAL,
                    profit_loss REAL,
                    confidence_calibration REAL,
                    prediction_period_days INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(model_name, sport, prediction_period_days, created_at)
                )
            """)
            
            # Insert metrics
            self.db.connection.execute("""
                INSERT OR REPLACE INTO performance_monitoring (
                    model_name, sport, total_predictions, correct_predictions,
                    accuracy, precision_score, recall_score, f1_score,
                    log_loss, brier_score, roi, profit_loss,
                    confidence_calibration, prediction_period_days
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics.model_name, metrics.sport, metrics.total_predictions,
                metrics.correct_predictions, metrics.accuracy, metrics.precision,
                metrics.recall, metrics.f1_score, metrics.log_loss,
                metrics.brier_score, metrics.roi, metrics.profit_loss,
                metrics.confidence_calibration, metrics.prediction_period_days
            ))
            
            self.db.connection.commit()
            logger.info(f"Stored performance metrics for {metrics.model_name} in {metrics.sport}")
            
        except Exception as e:
            logger.error(f"Error storing performance metrics: {e}")
    
    def _create_empty_metrics(self, model_name: str, sport: str, days: int) -> ModelPerformanceMetrics:
        """Create empty metrics when no data is available."""
        return ModelPerformanceMetrics(
            model_name=model_name,
            sport=sport,
            total_predictions=0,
            correct_predictions=0,
            accuracy=0.0,
            precision=0.0,
            recall=0.0,
            f1_score=0.0,
            log_loss=1.0,
            brier_score=0.5,
            roi=0.0,
            profit_loss=0.0,
            confidence_calibration=0.0,
            prediction_period_days=days,
            last_updated=datetime.now().isoformat()
        )
    
    def generate_performance_report(self, days: int = 30) -> Dict[str, Any]:
        """Generate comprehensive performance report for all models."""
        report = {
            'report_date': datetime.now().isoformat(),
            'period_days': days,
            'sports': {}
        }
        
        for sport, config in self.sports_config.items():
            sport_metrics = []
            
            for model_name in config['model_names']:
                metrics = self.calculate_model_accuracy(sport, model_name, days)
                sport_metrics.append({
                    'model_name': metrics.model_name,
                    'accuracy': metrics.accuracy,
                    'total_predictions': metrics.total_predictions,
                    'roi': metrics.roi,
                    'calibration': metrics.confidence_calibration,
                    'f1_score': metrics.f1_score
                })
            
            report['sports'][sport] = sport_metrics
        
        return report
    
    def close(self):
        """Close database connection."""
        self.db.close()

def run_performance_monitoring():
    """Run performance monitoring for all models."""
    print("🔍 STAKEBRAIN PERFORMANCE MONITORING")
    print("=" * 50)
    
    monitor = PerformanceMonitoringSystem()
    
    try:
        # Generate 30-day performance report
        report = monitor.generate_performance_report(days=30)
        
        print(f"📊 Performance Report - {report['report_date'][:10]}")
        print(f"📅 Period: Last {report['period_days']} days")
        print()
        
        for sport, metrics_list in report['sports'].items():
            print(f"🏆 {sport.upper()} MODELS:")
            print("-" * 30)
            
            for metrics in metrics_list:
                print(f"  📈 {metrics['model_name']}:")
                print(f"     Accuracy: {metrics['accuracy']:.1%}")
                print(f"     Predictions: {metrics['total_predictions']}")
                print(f"     ROI: {metrics['roi']:+.1f}%")
                print(f"     Calibration: {metrics['calibration']:.1%}")
                print(f"     F1 Score: {metrics['f1_score']:.3f}")
                print()
        
        print("✅ Performance monitoring complete!")
        
    except Exception as e:
        print(f"❌ Error in performance monitoring: {e}")
        
    finally:
        monitor.close()

if __name__ == "__main__":
    run_performance_monitoring()
