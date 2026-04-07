#!/usr/bin/env python3
"""
Train Basketball Elo Model on NBA data from GitHub sources.
Implements team-based Elo ratings with home court advantage.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
from typing import Dict, Tuple, List
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from models.basketball.elo_model import BasketballEloModel
from models.basketball.ensemble import BasketballEnsemble

class BasketballModelTrainer:
    """Professional Basketball Model Trainer using NBA data."""
    
    def __init__(self):
        """Initialize the trainer."""
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.model = None
        self.ensemble = None
        
    def load_training_data(self) -> pd.DataFrame:
        """Load basketball training data from database."""
        print("Loading basketball training data...")
        
        # Query basketball fixtures with results
        query = """
        SELECT 
            f.id,
            f.home_team_id,
            f.away_team_id,
            f.start_time as match_date,
            f.home_score,
            f.away_score,
            f.result,
            f.metadata,
            ht.name as home_team_name,
            at.name as away_team_name
        FROM fixtures f
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id = 4 
        AND f.result IS NOT NULL
        AND f.result IN ('home_win', 'away_win')
        ORDER BY f.start_time
        """
        
        matches_df = pd.read_sql_query(query, self.db.connection)
        
        print(f"Loaded {len(matches_df)} basketball matches")
        
        if len(matches_df) == 0:
            print("No basketball matches found. Creating sample data for demonstration...")
            return self._create_sample_data()
        
        return matches_df
    
    def _create_sample_data(self) -> pd.DataFrame:
        """Create sample NBA data for model training demonstration."""
        print("Creating sample NBA data...")
        
        # Create sample teams (simplified NBA teams)
        teams = [
            "Lakers", "Warriors", "Celtics", "Heat", "Nets", "76ers",
            "Bucks", "Nuggets", "Suns", "Clippers", "Mavericks", "Grizzlies"
        ]
        
        # Generate sample matches
        matches = []
        start_date = datetime(2023, 10, 1)
        
        for i in range(200):  # 200 sample matches
            home_team = np.random.choice(teams)
            away_team = np.random.choice([t for t in teams if t != home_team])
            
            # Simulate realistic NBA scores
            home_score = np.random.randint(95, 130)
            away_score = np.random.randint(95, 130)
            
            # Add slight home advantage
            if np.random.random() < 0.55:  # 55% home win rate
                if home_score <= away_score:
                    home_score = away_score + np.random.randint(1, 10)
            
            result = 'home_win' if home_score > away_score else 'away_win'
            
            match_date = start_date + timedelta(days=i//3)  # ~3 games per day
            
            matches.append({
                'id': i + 1,
                'home_team_id': teams.index(home_team) + 1,
                'away_team_id': teams.index(away_team) + 1,
                'match_date': match_date,
                'home_score': home_score,
                'away_score': away_score,
                'result': result,
                'home_team_name': home_team,
                'away_team_name': away_team,
                'metadata': json.dumps({'sample_data': True, 'season': '2023-24'})
            })
        
        return pd.DataFrame(matches)
    
    def train_elo_model(self, matches_df: pd.DataFrame) -> BasketballEloModel:
        """Train the Basketball Elo model."""
        print("\nTraining Basketball Elo Model")
        print("=" * 40)
        
        # Initialize model
        config = {'models': {'basketball': {}}}
        model = BasketballEloModel(config)
        
        # Train model
        model.train(matches_df)
        
        # Calculate training statistics
        if model.match_predictions:
            correct = sum(1 for pred in model.match_predictions if pred['correct'])
            total = len(model.match_predictions)
            accuracy = correct / total
            
            print(f"Training completed:")
            print(f"  Matches processed: {total}")
            print(f"  Prediction accuracy: {accuracy:.1%}")
            print(f"  Teams rated: {len(model.team_ratings)}")
        
        return model
    
    def train_ensemble_model(self, matches_df: pd.DataFrame) -> BasketballEnsemble:
        """Train the Basketball ensemble model."""
        print("\nTraining Basketball Ensemble Model")
        print("=" * 40)
        
        # Initialize ensemble
        config = {'models': {'basketball': {}}}
        ensemble = BasketballEnsemble(config)
        
        # Train ensemble
        ensemble.train(matches_df)
        
        # Get performance metrics
        performance = ensemble.get_model_performance()
        
        print(f"Ensemble training completed:")
        for model_name, metrics in performance.items():
            print(f"  {model_name.title()} Model:")
            print(f"    Accuracy: {metrics['accuracy']:.1%}")
            print(f"    Predictions: {metrics['total_predictions']}")
        
        return ensemble
    
    def save_models(self, elo_model: BasketballEloModel, ensemble: BasketballEnsemble):
        """Save trained models."""
        print("\nSaving trained models...")
        
        # Create models directory
        models_dir = Path("models/basketball")
        models_dir.mkdir(parents=True, exist_ok=True)
        
        # Save Elo model
        elo_path = models_dir / "elo_model.pkl"
        elo_model.save_model(str(elo_path))
        print(f"Elo model saved to {elo_path}")
        
        # Save ensemble model
        ensemble_path = models_dir / "ensemble_model.pkl"
        ensemble.save_model(str(ensemble_path))
        print(f"Ensemble model saved to {ensemble_path}")
    
    def generate_team_report(self, model: BasketballEloModel):
        """Generate team strength report."""
        print("\nTeam Strength Report")
        print("=" * 40)
        
        report = model.get_team_strength_report()
        
        if not report.empty:
            print(report.to_string(index=False))
        else:
            print("No team data available")
    
    def test_predictions(self, ensemble: BasketballEnsemble, matches_df: pd.DataFrame):
        """Test predictions on recent matches."""
        print("\nTesting Predictions")
        print("=" * 40)
        
        # Get recent matches for testing
        recent_matches = matches_df.tail(10)
        
        for _, match in recent_matches.iterrows():
            if pd.notna(match['home_team_id']) and pd.notna(match['away_team_id']):
                prediction = ensemble.predict({
                    'home_team_id': int(match['home_team_id']),
                    'away_team_id': int(match['away_team_id'])
                })
                
                home_team = match.get('home_team_name', f"Team_{int(match['home_team_id'])}")
                away_team = match.get('away_team_name', f"Team_{int(match['away_team_id'])}")
                
                print(f"{home_team} vs {away_team}")
                print(f"  Prediction: Home {prediction['home']:.1%}, Away {prediction['away']:.1%}")
                print(f"  Actual: {match['result']} ({match['home_score']}-{match['away_score']})")
                
                predicted_winner = 'home' if prediction['home'] > prediction['away'] else 'away'
                actual_winner = match['result'].replace('_win', '')
                correct = predicted_winner == actual_winner
                print(f"  Correct: {'✓' if correct else '✗'}")
                print()


def main():
    """Main training function."""
    print("🏀 Basketball Model Training")
    print("=" * 50)
    
    trainer = BasketballModelTrainer()
    
    try:
        # Load training data
        matches_df = trainer.load_training_data()
        
        if len(matches_df) == 0:
            print("No training data available")
            return
        
        # Train Elo model
        elo_model = trainer.train_elo_model(matches_df)
        
        # Train ensemble model
        ensemble_model = trainer.train_ensemble_model(matches_df)
        
        # Save models
        trainer.save_models(elo_model, ensemble_model)
        
        # Generate reports
        trainer.generate_team_report(elo_model)
        trainer.test_predictions(ensemble_model, matches_df)
        
        print("\n🎉 Basketball model training completed successfully!")
        print("Models are ready for predictions.")
        
    except Exception as e:
        print(f"❌ Training failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
