#!/usr/bin/env python3
"""
Test prediction generation for all sports in StakeBrain.
Tests basketball and American football models alongside existing models.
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

class AllSportPredictionTester:
    """Test prediction generation for all sports."""
    
    def __init__(self):
        """Initialize the tester."""
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.models = {}
        
    def load_models(self):
        """Load all available prediction models."""
        print("Loading prediction models...")
        
        # Load Basketball models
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
        
        # Load American Football models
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
        
        # Try to load existing models (Tennis, Soccer)
        try:
            tennis_model_path = Path("models/tennis/elo_model.pkl")
            if tennis_model_path.exists():
                print("  ✓ Tennis model available")
            else:
                print("  ✗ Tennis model not found")
        except Exception as e:
            print(f"  ✗ Tennis model check failed: {e}")
        
        try:
            soccer_model_path = Path("models/soccer/simplified_model.pkl")
            if soccer_model_path.exists():
                print("  ✓ Soccer model available")
            else:
                print("  ✗ Soccer model not found")
        except Exception as e:
            print(f"  ✗ Soccer model check failed: {e}")
    
    def test_basketball_predictions(self):
        """Test basketball prediction generation."""
        print("\n🏀 Testing Basketball Predictions")
        print("=" * 40)
        
        if 'basketball' not in self.models:
            print("Basketball model not available")
            return
        
        model = self.models['basketball']
        
        # Get basketball fixtures
        query = """
        SELECT f.id, f.home_team_id, f.away_team_id, f.start_time,
               ht.name as home_team_name, at.name as away_team_name
        FROM fixtures f
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id = 4 
        AND f.home_team_id IS NOT NULL 
        AND f.away_team_id IS NOT NULL
        LIMIT 5
        """
        
        fixtures = pd.read_sql_query(query, self.db.connection)
        
        if len(fixtures) == 0:
            print("No basketball fixtures available for testing")
            return
        
        print(f"Testing {len(fixtures)} basketball fixtures:")
        
        for _, fixture in fixtures.iterrows():
            try:
                prediction = model.predict({
                    'home_team_id': int(fixture['home_team_id']),
                    'away_team_id': int(fixture['away_team_id'])
                })
                
                home_team = fixture.get('home_team_name', f"Team_{fixture['home_team_id']}")
                away_team = fixture.get('away_team_name', f"Team_{fixture['away_team_id']}")
                
                print(f"  {home_team} vs {away_team}")
                print(f"    Home: {prediction['home']:.1%}, Away: {prediction['away']:.1%}")
                
                # Store prediction in database
                self._store_prediction(fixture['id'], 'basketball_ensemble', 'match_winner', prediction)
                
            except Exception as e:
                print(f"  Error predicting fixture {fixture['id']}: {e}")
    
    def test_american_football_predictions(self):
        """Test American football prediction generation."""
        print("\n🏈 Testing American Football Predictions")
        print("=" * 40)
        
        if 'american_football' not in self.models:
            print("American Football model not available")
            return
        
        model = self.models['american_football']
        
        # Get American football fixtures
        query = """
        SELECT f.id, f.home_team_id, f.away_team_id, f.start_time,
               ht.name as home_team_name, at.name as away_team_name
        FROM fixtures f
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id = 5 
        AND f.home_team_id IS NOT NULL 
        AND f.away_team_id IS NOT NULL
        AND f.result IN ('home_win', 'away_win')
        LIMIT 5
        """
        
        fixtures = pd.read_sql_query(query, self.db.connection)
        
        if len(fixtures) == 0:
            print("No American football fixtures available for testing")
            return
        
        print(f"Testing {len(fixtures)} American football fixtures:")
        
        for _, fixture in fixtures.iterrows():
            try:
                prediction = model.predict({
                    'home_team_id': int(fixture['home_team_id']),
                    'away_team_id': int(fixture['away_team_id'])
                })
                
                home_team = fixture.get('home_team_name', f"Team_{fixture['home_team_id']}")
                away_team = fixture.get('away_team_name', f"Team_{fixture['away_team_id']}")
                
                print(f"  {home_team} vs {away_team}")
                print(f"    Home: {prediction['home']:.1%}, Away: {prediction['away']:.1%}")
                
                # Store prediction in database
                self._store_prediction(fixture['id'], 'american_football_ensemble', 'match_winner', prediction)
                
            except Exception as e:
                print(f"  Error predicting fixture {fixture['id']}: {e}")
    
    def _store_prediction(self, fixture_id: int, model_name: str, market_type: str, prediction: Dict[str, float]):
        """Store prediction in database."""
        try:
            cursor = self.db.connection.cursor()
            
            # Store each outcome as a separate prediction
            for outcome, probability in prediction.items():
                cursor.execute("""
                    INSERT INTO predictions (fixture_id, model_name, model_version, market_type, selection, probability, confidence)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (fixture_id, model_name, "1.0", market_type, outcome, probability, probability))
            
            self.db.connection.commit()
            
        except Exception as e:
            print(f"    Warning: Failed to store prediction: {e}")
    
    def generate_model_summary(self):
        """Generate summary of all loaded models."""
        print("\n📊 Model Summary")
        print("=" * 40)
        
        if not self.models:
            print("No models loaded")
            return
        
        for sport, model in self.models.items():
            print(f"{sport.title()} Model:")
            
            if hasattr(model, 'get_model_info'):
                info = model.get_model_info()
                print(f"  Type: {info.get('model_type', 'Unknown')}")
                print(f"  Trained: {info.get('is_trained', False)}")
                print(f"  Last Training: {info.get('last_training_date', 'Unknown')}")
                print(f"  Total Teams: {info.get('total_teams', 0)}")
            
            if hasattr(model, 'get_model_performance'):
                performance = model.get_model_performance()
                for model_name, metrics in performance.items():
                    print(f"  {model_name.title()} Performance:")
                    print(f"    Accuracy: {metrics.get('accuracy', 0):.1%}")
                    print(f"    Predictions: {metrics.get('total_predictions', 0)}")
            
            print()
    
    def check_prediction_storage(self):
        """Check stored predictions in database."""
        print("\n💾 Prediction Storage Check")
        print("=" * 40)
        
        # Count predictions by model
        query = """
        SELECT model_name, COUNT(*) as prediction_count
        FROM predictions
        GROUP BY model_name
        ORDER BY prediction_count DESC
        """
        
        results = pd.read_sql_query(query, self.db.connection)
        
        if len(results) == 0:
            print("No predictions stored in database")
        else:
            print("Stored predictions by model:")
            for _, row in results.iterrows():
                print(f"  {row['model_name']}: {row['prediction_count']} predictions")


def main():
    """Main testing function."""
    print("🎯 All Sport Prediction Testing")
    print("=" * 50)
    
    tester = AllSportPredictionTester()
    
    try:
        # Load models
        tester.load_models()
        
        # Test predictions for new sports
        tester.test_basketball_predictions()
        tester.test_american_football_predictions()
        
        # Generate model summary
        tester.generate_model_summary()
        
        # Check prediction storage
        tester.check_prediction_storage()
        
        print("\n🎉 All sport prediction testing completed!")
        
    except Exception as e:
        print(f"❌ Testing failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
