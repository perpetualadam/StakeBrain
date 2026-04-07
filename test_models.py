#!/usr/bin/env python3
"""
Test script for StakeBrain predictive models.
Tests soccer, tennis, and greyhound models with sample data.
"""

import sys
import logging
from pathlib import Path
import pandas as pd
from datetime import datetime, timedelta
import numpy as np

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from models.soccer.ensemble import SoccerEnsemble
from models.tennis.ensemble import TennisEnsemble
from models.greyhound.ensemble import GreyhoundEnsemble


def create_sample_soccer_data():
    """Create sample soccer training data."""
    np.random.seed(42)
    
    # Create sample teams
    teams = ['Arsenal', 'Chelsea', 'Liverpool', 'Man City', 'Man United', 'Tottenham']
    team_ids = {team: i+1 for i, team in enumerate(teams)}
    
    # Generate sample matches
    matches = []
    base_date = datetime.now() - timedelta(days=365)
    
    for i in range(200):  # 200 sample matches
        home_team = np.random.choice(teams)
        away_team = np.random.choice([t for t in teams if t != home_team])
        
        # Simulate match result with some realism
        home_strength = np.random.normal(1.5, 0.3)  # Home advantage
        away_strength = np.random.normal(1.0, 0.3)
        
        home_goals = max(0, int(np.random.poisson(home_strength)))
        away_goals = max(0, int(np.random.poisson(away_strength)))
        
        match_date = base_date + timedelta(days=i*2)
        
        matches.append({
            'home_team_id': team_ids[home_team],
            'away_team_id': team_ids[away_team],
            'home_goals': home_goals,
            'away_goals': away_goals,
            'match_date': match_date
        })
    
    return pd.DataFrame(matches)


def create_sample_tennis_data():
    """Create sample tennis training data."""
    np.random.seed(42)
    
    # Create sample players
    players = ['Djokovic', 'Nadal', 'Federer', 'Murray', 'Tsitsipas', 'Medvedev']
    player_ids = {player: i+1 for i, player in enumerate(players)}
    
    # Generate sample matches
    matches = []
    surfaces = ['hard', 'clay', 'grass']
    base_date = datetime.now() - timedelta(days=365)
    
    for i in range(150):  # 150 sample matches
        player1 = np.random.choice(players)
        player2 = np.random.choice([p for p in players if p != player1])
        surface = np.random.choice(surfaces)
        
        # Simulate match result (higher ranked player more likely to win)
        player1_rank = players.index(player1)
        player2_rank = players.index(player2)
        
        # Lower index = better player
        if player1_rank < player2_rank:
            winner_id = player_ids[player1]
        else:
            winner_id = player_ids[player2]
        
        # Add some randomness
        if np.random.random() < 0.2:  # 20% upset chance
            winner_id = player_ids[player2] if winner_id == player_ids[player1] else player_ids[player1]
        
        match_date = base_date + timedelta(days=i*2)
        sets_played = np.random.choice([3, 4, 5], p=[0.4, 0.4, 0.2])
        
        matches.append({
            'player1_id': player_ids[player1],
            'player2_id': player_ids[player2],
            'winner_id': winner_id,
            'surface': surface,
            'match_date': match_date,
            'sets_played': sets_played
        })
    
    return pd.DataFrame(matches)


def create_sample_greyhound_data():
    """Create sample greyhound racing data."""
    np.random.seed(42)
    
    # Create sample greyhounds
    greyhounds = [f'Greyhound_{i}' for i in range(1, 21)]  # 20 greyhounds
    greyhound_ids = {name: i+1 for i, name in enumerate(greyhounds)}
    
    # Generate sample races
    races = []
    base_date = datetime.now() - timedelta(days=180)
    
    for race_id in range(1, 101):  # 100 races
        race_date = base_date + timedelta(days=race_id)
        distance = np.random.choice([400, 500, 600, 800])
        track_condition = np.random.choice(['fast', 'good', 'slow'], p=[0.3, 0.5, 0.2])
        
        # Select 6-8 greyhounds for this race
        num_runners = np.random.randint(6, 9)
        race_greyhounds = np.random.choice(greyhounds, size=num_runners, replace=False)
        
        # Assign finishing positions
        positions = list(range(1, num_runners + 1))
        np.random.shuffle(positions)
        
        for i, greyhound in enumerate(race_greyhounds):
            races.append({
                'race_id': race_id,
                'greyhound_id': greyhound_ids[greyhound],
                'finishing_position': positions[i],
                'trap': i + 1,
                'distance': distance,
                'track_id': f'Track_{np.random.randint(1, 4)}',
                'track_condition': track_condition,
                'race_date': race_date
            })
    
    return pd.DataFrame(races)


def test_soccer_model():
    """Test soccer ensemble model."""
    print("\n" + "="*50)
    print("🥅 TESTING SOCCER MODEL")
    print("="*50)
    
    try:
        config = load_config()
        model = SoccerEnsemble(config)
        
        # Create and train on sample data
        training_data = create_sample_soccer_data()
        print(f"Training on {len(training_data)} matches...")
        
        model.train(training_data)
        print("✓ Training completed")
        
        # Test prediction
        fixture_data = {
            'home_team_id': 1,  # Arsenal
            'away_team_id': 2   # Chelsea
        }
        
        prediction = model.predict(fixture_data)
        print(f"✓ Prediction: {prediction}")
        
        # Test performance metrics
        performance = model.get_performance_metrics()
        print(f"✓ Performance: {performance}")
        
        # Test model explanation
        explanation = model.explain_prediction(fixture_data, prediction)
        print(f"✓ Explanation available: {len(explanation)} fields")
        
        return True
        
    except Exception as e:
        print(f"✗ Soccer model test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_tennis_model():
    """Test tennis ensemble model."""
    print("\n" + "="*50)
    print("🎾 TESTING TENNIS MODEL")
    print("="*50)
    
    try:
        config = load_config()
        model = TennisEnsemble(config)
        
        # Create and train on sample data
        training_data = create_sample_tennis_data()
        print(f"Training on {len(training_data)} matches...")
        
        model.train(training_data)
        print("✓ Training completed")
        
        # Test prediction
        fixture_data = {
            'player1_id': 1,  # Djokovic
            'player2_id': 2,  # Nadal
            'surface': 'clay'
        }
        
        prediction = model.predict(fixture_data)
        print(f"✓ Prediction: {prediction}")
        
        # Test performance metrics
        performance = model.get_performance_metrics()
        print(f"✓ Performance: {performance}")
        
        # Test surface-specific features
        surface_perf = model.get_surface_performance('clay')
        print(f"✓ Surface performance: {surface_perf}")
        
        return True
        
    except Exception as e:
        print(f"✗ Tennis model test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_greyhound_model():
    """Test greyhound ensemble model."""
    print("\n" + "="*50)
    print("🐕 TESTING GREYHOUND MODEL")
    print("="*50)
    
    try:
        config = load_config()
        model = GreyhoundEnsemble(config)
        
        # Create and train on sample data
        training_data = create_sample_greyhound_data()
        print(f"Training on {len(training_data)} race results...")
        
        model.train(training_data)
        print("✓ Training completed")
        
        # Test prediction
        fixture_data = {
            'greyhounds': [
                {'greyhound_id': 1, 'trap': 1},
                {'greyhound_id': 2, 'trap': 2},
                {'greyhound_id': 3, 'trap': 3},
                {'greyhound_id': 4, 'trap': 4},
                {'greyhound_id': 5, 'trap': 5},
                {'greyhound_id': 6, 'trap': 6}
            ],
            'distance': 500,
            'track_id': 'Track_1',
            'track_condition': 'good'
        }
        
        prediction = model.predict(fixture_data)
        print(f"✓ Prediction: {prediction}")
        
        # Test performance metrics
        performance = model.get_performance_metrics()
        print(f"✓ Performance: {performance}")
        
        # Test feature importance
        importance = model.get_feature_importance()
        print(f"✓ Feature importance: {len(importance)} features")
        
        return True
        
    except Exception as e:
        print(f"✗ Greyhound model test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_model_integration():
    """Test model integration with core engine."""
    print("\n" + "="*50)
    print("🔗 TESTING MODEL INTEGRATION")
    print("="*50)

    try:
        # Test importing models directly
        from models.soccer.ensemble import SoccerEnsemble
        from models.tennis.ensemble import TennisEnsemble
        from models.greyhound.ensemble import GreyhoundEnsemble

        config = load_config()

        # Test that models can be instantiated
        soccer_model = SoccerEnsemble(config)
        tennis_model = TennisEnsemble(config)
        greyhound_model = GreyhoundEnsemble(config)

        print("✓ Soccer ensemble model instantiated")
        print("✓ Tennis ensemble model instantiated")
        print("✓ Greyhound ensemble model instantiated")

        # Test that models have required methods
        required_methods = ['train', 'predict', 'update_ratings', 'get_performance_metrics']

        for model_name, model in [('Soccer', soccer_model), ('Tennis', tennis_model), ('Greyhound', greyhound_model)]:
            for method in required_methods:
                if hasattr(model, method):
                    print(f"✓ {model_name} model has {method} method")
                else:
                    print(f"✗ {model_name} model missing {method} method")
                    return False

        print("✓ All models integrated successfully with required interface")
        return True

    except Exception as e:
        print(f"✗ Model integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all model tests."""
    print("🧠 StakeBrain Predictive Models Test Suite")
    print("=" * 60)
    
    # Setup logging
    config = load_config()
    setup_logging(config)
    
    tests = [
        test_soccer_model,
        test_tennis_model,
        test_greyhound_model,
        test_model_integration
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} crashed: {e}")
    
    print("\n" + "=" * 60)
    print(f"Model Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All model tests passed! Predictive models are working correctly.")
        return 0
    else:
        print("❌ Some model tests failed. Check the output above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
