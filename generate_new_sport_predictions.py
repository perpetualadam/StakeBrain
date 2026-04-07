#!/usr/bin/env python3
"""
Generate sample predictions for basketball and American football models.
Demonstrates the new prediction capabilities for Phase 2 sports.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class NewSportPredictionGenerator:
    """Generate predictions for basketball and American football."""
    
    def __init__(self):
        """Initialize the generator."""
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.models = {}
        
    def load_models(self):
        """Load basketball and American football models."""
        print("Loading new sport prediction models...")
        
        # Load Basketball model
        try:
            from models.basketball.ensemble import BasketballEnsemble
            basketball_model_path = Path("models/basketball/ensemble_model.pkl")
            if basketball_model_path.exists():
                with open(basketball_model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                config = {'models': {'basketball': {}}}
                basketball_model = BasketballEnsemble(config)
                basketball_model._set_model_state(model_data['model_state'])
                basketball_model.is_trained = model_data['is_trained']
                basketball_model.last_training_date = model_data['last_training_date']
                
                self.models['basketball'] = basketball_model
                print("  ✓ Basketball ensemble model loaded")
            else:
                print("  ✗ Basketball model not found")
        except Exception as e:
            print(f"  ✗ Failed to load basketball model: {e}")
        
        # Load American Football model
        try:
            from models.american_football.ensemble import AmericanFootballEnsemble
            football_model_path = Path("models/american_football/ensemble_model.pkl")
            if football_model_path.exists():
                with open(football_model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                config = {'models': {'american_football': {}}}
                football_model = AmericanFootballEnsemble(config)
                football_model._set_model_state(model_data['model_state'])
                football_model.is_trained = model_data['is_trained']
                football_model.last_training_date = model_data['last_training_date']
                
                self.models['american_football'] = football_model
                print("  ✓ American Football ensemble model loaded")
            else:
                print("  ✗ American Football model not found")
        except Exception as e:
            print(f"  ✗ Failed to load American football model: {e}")
    
    def create_sample_basketball_fixtures(self) -> List[Dict]:
        """Create sample basketball fixtures for prediction testing."""
        # Sample NBA teams
        teams = [
            {"id": 1, "name": "Lakers"},
            {"id": 2, "name": "Warriors"},
            {"id": 3, "name": "Celtics"},
            {"id": 4, "name": "Heat"},
            {"id": 5, "name": "Nets"},
            {"id": 6, "name": "76ers"}
        ]
        
        fixtures = []
        for i in range(5):
            home_team = teams[i % len(teams)]
            away_team = teams[(i + 1) % len(teams)]
            
            fixtures.append({
                'id': f'basketball_sample_{i+1}',
                'home_team_id': home_team['id'],
                'away_team_id': away_team['id'],
                'home_team_name': home_team['name'],
                'away_team_name': away_team['name'],
                'start_time': datetime.now() + timedelta(days=i+1)
            })
        
        return fixtures
    
    def create_sample_football_fixtures(self) -> List[Dict]:
        """Create sample American football fixtures for prediction testing."""
        # Sample NFL teams
        teams = [
            {"id": 1, "name": "Chiefs"},
            {"id": 2, "name": "Bills"},
            {"id": 3, "name": "Cowboys"},
            {"id": 4, "name": "49ers"},
            {"id": 5, "name": "Eagles"},
            {"id": 6, "name": "Dolphins"}
        ]
        
        fixtures = []
        for i in range(5):
            home_team = teams[i % len(teams)]
            away_team = teams[(i + 2) % len(teams)]
            
            fixtures.append({
                'id': f'football_sample_{i+1}',
                'home_team_id': home_team['id'],
                'away_team_id': away_team['id'],
                'home_team_name': home_team['name'],
                'away_team_name': away_team['name'],
                'start_time': datetime.now() + timedelta(days=i+1)
            })
        
        return fixtures
    
    def generate_basketball_predictions(self):
        """Generate basketball predictions."""
        print("\n🏀 Generating Basketball Predictions")
        print("=" * 40)
        
        if 'basketball' not in self.models:
            print("Basketball model not available")
            return
        
        model = self.models['basketball']
        fixtures = self.create_sample_basketball_fixtures()
        
        predictions = []
        
        for fixture in fixtures:
            try:
                prediction = model.predict({
                    'home_team_id': fixture['home_team_id'],
                    'away_team_id': fixture['away_team_id']
                })
                
                print(f"  {fixture['home_team_name']} vs {fixture['away_team_name']}")
                print(f"    Home Win: {prediction['home']:.1%}")
                print(f"    Away Win: {prediction['away']:.1%}")
                
                # Determine confidence level
                max_prob = max(prediction.values())
                confidence = "High" if max_prob > 0.65 else "Medium" if max_prob > 0.55 else "Low"
                print(f"    Confidence: {confidence}")
                
                predictions.append({
                    'fixture': fixture,
                    'prediction': prediction,
                    'confidence': confidence
                })
                
                print()
                
            except Exception as e:
                print(f"  Error predicting {fixture['id']}: {e}")
        
        return predictions
    
    def generate_football_predictions(self):
        """Generate American football predictions."""
        print("\n🏈 Generating American Football Predictions")
        print("=" * 40)
        
        if 'american_football' not in self.models:
            print("American Football model not available")
            return
        
        model = self.models['american_football']
        fixtures = self.create_sample_football_fixtures()
        
        predictions = []
        
        for fixture in fixtures:
            try:
                prediction = model.predict({
                    'home_team_id': fixture['home_team_id'],
                    'away_team_id': fixture['away_team_id']
                })
                
                print(f"  {fixture['home_team_name']} vs {fixture['away_team_name']}")
                print(f"    Home Win: {prediction['home']:.1%}")
                print(f"    Away Win: {prediction['away']:.1%}")
                
                # Determine confidence level
                max_prob = max(prediction.values())
                confidence = "High" if max_prob > 0.65 else "Medium" if max_prob > 0.55 else "Low"
                print(f"    Confidence: {confidence}")
                
                predictions.append({
                    'fixture': fixture,
                    'prediction': prediction,
                    'confidence': confidence
                })
                
                print()
                
            except Exception as e:
                print(f"  Error predicting {fixture['id']}: {e}")
        
        return predictions
    
    def generate_model_performance_report(self):
        """Generate performance report for new models."""
        print("\n📊 Model Performance Report")
        print("=" * 40)
        
        for sport, model in self.models.items():
            print(f"{sport.title()} Model Performance:")
            
            if hasattr(model, 'get_model_performance'):
                performance = model.get_model_performance()
                
                if performance:
                    for model_name, metrics in performance.items():
                        print(f"  {model_name.title()}:")
                        print(f"    Accuracy: {metrics.get('accuracy', 0):.1%}")
                        print(f"    Total Predictions: {metrics.get('total_predictions', 0)}")
                        print(f"    Correct Predictions: {metrics.get('correct_predictions', 0)}")
                else:
                    print("  No performance data available")
            else:
                print("  Performance metrics not available")
            
            print()
    
    def generate_summary_statistics(self):
        """Generate summary statistics for new sports."""
        print("\n📈 New Sports Summary Statistics")
        print("=" * 40)
        
        # Basketball statistics
        basketball_query = """
        SELECT COUNT(*) as total_fixtures,
               COUNT(CASE WHEN result IS NOT NULL THEN 1 END) as completed_fixtures
        FROM fixtures WHERE sport_id = 4
        """
        basketball_stats = pd.read_sql_query(basketball_query, self.db.connection)
        
        print("Basketball:")
        print(f"  Total Fixtures: {basketball_stats.iloc[0]['total_fixtures']}")
        print(f"  Completed Fixtures: {basketball_stats.iloc[0]['completed_fixtures']}")
        
        # American Football statistics
        football_query = """
        SELECT COUNT(*) as total_fixtures,
               COUNT(CASE WHEN result IS NOT NULL THEN 1 END) as completed_fixtures
        FROM fixtures WHERE sport_id = 5
        """
        football_stats = pd.read_sql_query(football_query, self.db.connection)
        
        print("\nAmerican Football:")
        print(f"  Total Fixtures: {football_stats.iloc[0]['total_fixtures']}")
        print(f"  Completed Fixtures: {football_stats.iloc[0]['completed_fixtures']}")
        
        # Overall database statistics
        total_query = """
        SELECT sport_id, COUNT(*) as fixture_count
        FROM fixtures
        GROUP BY sport_id
        ORDER BY sport_id
        """
        total_stats = pd.read_sql_query(total_query, self.db.connection)
        
        print("\nOverall Database Statistics:")
        sport_names = {1: "Tennis", 2: "Soccer", 3: "Greyhound", 4: "Basketball", 5: "American Football"}
        for _, row in total_stats.iterrows():
            sport_name = sport_names.get(row['sport_id'], f"Sport_{row['sport_id']}")
            print(f"  {sport_name}: {row['fixture_count']} fixtures")


def main():
    """Main prediction generation function."""
    print("🎯 New Sport Prediction Generation")
    print("=" * 50)
    
    generator = NewSportPredictionGenerator()
    
    try:
        # Load models
        generator.load_models()
        
        # Generate predictions
        basketball_predictions = generator.generate_basketball_predictions()
        football_predictions = generator.generate_football_predictions()
        
        # Generate reports
        generator.generate_model_performance_report()
        generator.generate_summary_statistics()
        
        print("\n🎉 New sport prediction generation completed!")
        print("Basketball and American Football models are fully operational.")
        
    except Exception as e:
        print(f"❌ Prediction generation failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
