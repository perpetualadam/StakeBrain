#!/usr/bin/env python3
"""
Test predictions with newly trained models.
"""

import sys
sys.path.append('.')

from data.database import StakeBrainDB
import pandas as pd
import pickle
from pathlib import Path

def load_trained_tennis_model():
    """Load the trained tennis Elo model."""
    model_path = "models/tennis/elo_model.pkl"
    if Path(model_path).exists():
        with open(model_path, 'rb') as f:
            return pickle.load(f)
    return None

def load_trained_soccer_model():
    """Load the trained soccer simplified model."""
    model_path = "models/soccer/simplified_model.pkl"
    if Path(model_path).exists():
        with open(model_path, 'rb') as f:
            return pickle.load(f)
    return None

def test_tennis_predictions():
    """Test tennis predictions with trained model."""
    print('🎾 TESTING TRAINED TENNIS MODEL PREDICTIONS')
    print('=' * 50)

    # Load trained model
    tennis_model = load_trained_tennis_model()
    if not tennis_model:
        print('❌ Tennis model file not found')
        return

    print(f'✅ Loaded trained tennis model')
    print(f'   Players rated: {len(tennis_model["player_ratings"])}')
    print(f'   K-factor: {tennis_model["k_factor"]}')
    print(f'   Trained date: {tennis_model["trained_date"]}')
    print()
    
    # Get upcoming tennis fixtures
    db = StakeBrainDB('data/stakebrain_production.db')
    
    tennis_query = '''
    SELECT id, player1_name, player2_name, start_time,
           CASE WHEN data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
    FROM fixtures 
    WHERE sport_id = 1 AND start_time > datetime('now')
    ORDER BY start_time 
    LIMIT 10
    '''
    
    tennis_fixtures = pd.read_sql_query(tennis_query, db.connection)
    
    if len(tennis_fixtures) == 0:
        print('No upcoming tennis fixtures found')
        db.close()
        return
    
    print(f'Found {len(tennis_fixtures)} upcoming tennis fixtures for testing')
    print()
    
    successful_predictions = 0
    total_predictions = 0
    confidence_scores = []
    
    for _, fixture in tennis_fixtures.iterrows():
        total_predictions += 1
        
        try:
            # Create fixture data for prediction
            fixture_data = {
                'player1_name': fixture['player1_name'],
                'player2_name': fixture['player2_name'],
                'start_time': fixture['start_time']
            }
            
            # Generate prediction using trained model data
            player1 = fixture['player1_name']
            player2 = fixture['player2_name']

            # Check if players exist in ratings
            player_ratings = tennis_model["player_ratings"]
            if player1 in player_ratings and player2 in player_ratings:
                # Get player ratings (stored as floats)
                p1_rating = player_ratings[player1]
                p2_rating = player_ratings[player2]

                # Calculate win probability using Elo formula
                rating_diff = p1_rating - p2_rating
                p1_prob = 1 / (1 + 10 ** (-rating_diff / 400))
                p2_prob = 1 - p1_prob

                prediction = {
                    'player1_win_prob': p1_prob,
                    'player2_win_prob': p2_prob
                }
            else:
                prediction = None
            
            if prediction:
                successful_predictions += 1
                p1_prob = prediction.get('player1_win_prob', 0.5)
                p2_prob = prediction.get('player2_win_prob', 0.5)
                confidence = abs(p1_prob - 0.5) * 2  # Convert to confidence score
                confidence_scores.append(confidence)
                
                print(f'✅ {fixture["player1_name"]} vs {fixture["player2_name"]} ({fixture["data_source"]})')
                print(f'   Player 1 win probability: {p1_prob:.1%}')
                print(f'   Player 2 win probability: {p2_prob:.1%}')
                print(f'   Confidence: {confidence:.1%}')
                print()
            else:
                print(f'⚠️  No prediction for {fixture["player1_name"]} vs {fixture["player2_name"]} (insufficient data)')
                print()
                
        except Exception as e:
            print(f'❌ Prediction failed for {fixture["player1_name"]} vs {fixture["player2_name"]}: {e}')
            print()
    
    # Calculate statistics
    success_rate = (successful_predictions / total_predictions) * 100 if total_predictions > 0 else 0
    avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
    
    print(f'📊 TENNIS PREDICTION RESULTS:')
    print(f'   Success rate: {successful_predictions}/{total_predictions} ({success_rate:.1f}%)')
    print(f'   Average confidence: {avg_confidence:.1%}')
    print(f'   High confidence predictions (>70%): {sum(1 for c in confidence_scores if c > 0.7)}')
    print()
    
    db.close()
    return {
        'success_rate': success_rate,
        'avg_confidence': avg_confidence,
        'total_predictions': total_predictions,
        'successful_predictions': successful_predictions
    }

def test_soccer_predictions():
    """Test soccer predictions with trained model."""
    print('⚽ TESTING TRAINED SOCCER MODEL PREDICTIONS')
    print('=' * 50)
    
    # Load trained model
    soccer_model = load_trained_soccer_model()
    if not soccer_model:
        print('❌ Soccer model file not found')
        return
    
    print(f'✅ Loaded trained soccer model')
    print(f'   Teams rated: {len(soccer_model["team_stats"])}')
    print(f'   Home advantage: {soccer_model["home_advantage"]:.3f}')
    print(f'   Trained date: {soccer_model["trained_date"]}')
    print()
    
    # Get upcoming soccer fixtures
    db = StakeBrainDB('data/stakebrain_production.db')
    
    soccer_query = '''
    SELECT f.id, ht.name as home_team, at.name as away_team, f.start_time,
           CASE WHEN f.data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
    FROM fixtures f
    JOIN teams ht ON f.home_team_id = ht.id
    JOIN teams at ON f.away_team_id = at.id
    WHERE f.sport_id = 2 AND f.start_time > datetime('now')
    ORDER BY f.start_time 
    LIMIT 10
    '''
    
    soccer_fixtures = pd.read_sql_query(soccer_query, db.connection)
    
    if len(soccer_fixtures) == 0:
        print('No upcoming soccer fixtures found')
        db.close()
        return
    
    print(f'Found {len(soccer_fixtures)} upcoming soccer fixtures for testing')
    print()
    
    successful_predictions = 0
    total_predictions = 0
    confidence_scores = []
    
    for _, fixture in soccer_fixtures.iterrows():
        total_predictions += 1
        
        try:
            # Generate prediction using trained model data
            home_team = fixture['home_team']
            away_team = fixture['away_team']

            # Check if teams exist in stats
            team_stats = soccer_model["team_stats"]
            if home_team in team_stats and away_team in team_stats:
                # Get team ratings
                home_rating = team_stats[home_team]['rating']
                away_rating = team_stats[away_team]['rating']
                home_advantage = soccer_model["home_advantage"]

                # Calculate win probabilities (simplified model)
                home_strength = home_rating + home_advantage
                away_strength = away_rating

                # Convert to probabilities (simplified approach)
                total_strength = home_strength + away_strength + 50  # Draw baseline
                home_prob = home_strength / total_strength
                away_prob = away_strength / total_strength
                draw_prob = 50 / total_strength

                # Normalize to ensure they sum to 1
                total_prob = home_prob + draw_prob + away_prob
                home_prob /= total_prob
                draw_prob /= total_prob
                away_prob /= total_prob

                prediction = {
                    'home_win_prob': home_prob,
                    'draw_prob': draw_prob,
                    'away_win_prob': away_prob
                }
            else:
                prediction = None
            
            if prediction:
                successful_predictions += 1
                home_prob = prediction.get('home_win_prob', 0.33)
                draw_prob = prediction.get('draw_prob', 0.33)
                away_prob = prediction.get('away_win_prob', 0.33)
                
                # Calculate confidence as deviation from uniform distribution
                max_prob = max(home_prob, draw_prob, away_prob)
                confidence = (max_prob - 0.33) / 0.67  # Normalize to 0-1
                confidence_scores.append(confidence)
                
                print(f'✅ {fixture["home_team"]} vs {fixture["away_team"]} ({fixture["data_source"]})')
                print(f'   Home win probability: {home_prob:.1%}')
                print(f'   Draw probability: {draw_prob:.1%}')
                print(f'   Away win probability: {away_prob:.1%}')
                print(f'   Confidence: {confidence:.1%}')
                print()
            else:
                print(f'⚠️  No prediction for {fixture["home_team"]} vs {fixture["away_team"]} (insufficient data)')
                print()
                
        except Exception as e:
            print(f'❌ Prediction failed for {fixture["home_team"]} vs {fixture["away_team"]}: {e}')
            print()
    
    # Calculate statistics
    success_rate = (successful_predictions / total_predictions) * 100 if total_predictions > 0 else 0
    avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
    
    print(f'📊 SOCCER PREDICTION RESULTS:')
    print(f'   Success rate: {successful_predictions}/{total_predictions} ({success_rate:.1f}%)')
    print(f'   Average confidence: {avg_confidence:.1%}')
    print(f'   High confidence predictions (>70%): {sum(1 for c in confidence_scores if c > 0.7)}')
    print()
    
    db.close()
    return {
        'success_rate': success_rate,
        'avg_confidence': avg_confidence,
        'total_predictions': total_predictions,
        'successful_predictions': successful_predictions
    }

def main():
    """Test predictions with trained models."""
    print('=== TESTING PREDICTIONS WITH TRAINED MODELS ===')
    print()
    
    # Test tennis predictions
    tennis_results = test_tennis_predictions()
    
    # Test soccer predictions  
    soccer_results = test_soccer_predictions()
    
    # Summary
    print('📋 TRAINED MODEL PREDICTION TESTING SUMMARY')
    print('=' * 50)
    
    if tennis_results:
        print(f'🎾 Tennis: {tennis_results["success_rate"]:.1f}% success rate, {tennis_results["avg_confidence"]:.1%} avg confidence')
    
    if soccer_results:
        print(f'⚽ Soccer: {soccer_results["success_rate"]:.1f}% success rate, {soccer_results["avg_confidence"]:.1%} avg confidence')
    
    print()
    print('✅ Trained model prediction testing completed')

if __name__ == "__main__":
    main()
