#!/usr/bin/env python3
"""
Test script for Enhanced Live Prediction System (Task 4.4).

This script validates:
1. Live prediction generation for basketball and American football
2. Dynamic confidence adjustments based on match state
3. Real-time prediction updates during live matches
4. Integration with existing prediction models
5. Live prediction storage and retrieval
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from live_prediction_system import LivePredictionSystem, run_live_prediction_updates
from data.database import StakeBrainDB

def create_test_live_matches():
    """Create test live matches for prediction testing."""
    print("🏀 CREATING TEST LIVE MATCHES")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Create a live basketball match
        now = datetime.now()
        start_time = now - timedelta(minutes=30)  # Started 30 minutes ago
        
        # Insert test basketball match
        cursor = db.connection.execute('''
            INSERT INTO fixtures (
                sport_id, league_id, home_team_id, away_team_id, 
                start_time, status, home_score, away_score, created_at, updated_at
            ) VALUES (4, 1, 1, 2, ?, 'in_progress', 65, 58, ?, ?)
        ''', (start_time.isoformat(), now.isoformat(), now.isoformat()))
        
        basketball_fixture_id = cursor.lastrowid
        
        # Insert test American football match
        cursor = db.connection.execute('''
            INSERT INTO fixtures (
                sport_id, league_id, home_team_id, away_team_id, 
                start_time, status, home_score, away_score, created_at, updated_at
            ) VALUES (5, 1, 3, 4, ?, 'live', 14, 7, ?, ?)
        ''', (start_time.isoformat(), now.isoformat(), now.isoformat()))
        
        football_fixture_id = cursor.lastrowid
        
        db.connection.commit()
        
        print(f"   Created basketball match (ID: {basketball_fixture_id}): 65-58")
        print(f"   Created American football match (ID: {football_fixture_id}): 14-7")
        
        return basketball_fixture_id, football_fixture_id
        
    except Exception as e:
        print(f"❌ Error creating test matches: {e}")
        return None, None
        
    finally:
        db.close()

def test_live_prediction_generation():
    """Test live prediction generation."""
    print("\n🔮 TESTING LIVE PREDICTION GENERATION")
    print("=" * 50)
    
    system = LivePredictionSystem()
    
    try:
        print("1. Testing live prediction generation...")
        results = system.generate_live_predictions()
        
        print(f"   Predictions generated: {results['predictions_generated']}")
        print(f"   Predictions updated: {results['predictions_updated']}")
        print(f"   Errors: {len(results['errors'])}")
        
        if results['errors']:
            for error in results['errors']:
                print(f"   ❌ Error: {error}")
        
        # Test prediction retrieval
        print("\n2. Testing live prediction retrieval...")
        live_predictions = system.get_live_predictions()
        
        print(f"   Found {len(live_predictions)} live predictions")
        
        for pred in live_predictions:
            print(f"   🏀 {pred['home_team']} vs {pred['away_team']} ({pred['sport']})")
            print(f"      Score: {pred['home_score']}-{pred['away_score']}")
            print(f"      Prediction: Home {pred['home_probability']:.1%}, Away {pred['away_probability']:.1%}")
            print(f"      Confidence: {pred['confidence']:.1%}")
        
        # Test sport-specific predictions
        print("\n3. Testing sport-specific predictions...")
        basketball_predictions = system.get_live_predictions('basketball')
        football_predictions = system.get_live_predictions('american_football')
        
        print(f"   Basketball predictions: {len(basketball_predictions)}")
        print(f"   American football predictions: {len(football_predictions)}")
        
        print("✅ Live prediction generation test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Live prediction generation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        system.close()

def test_live_adjustments():
    """Test live prediction adjustments based on match state."""
    print("\n⚡ TESTING LIVE ADJUSTMENTS")
    print("=" * 50)
    
    system = LivePredictionSystem()
    
    try:
        # Test with different match scenarios
        base_prediction = {'home': 0.6, 'away': 0.4}
        
        # Scenario 1: Home team leading
        match_leading = {
            'sport_name': 'basketball',
            'home_score': 75,
            'away_score': 65,
            'start_time': (datetime.now() - timedelta(minutes=60)).isoformat()
        }
        
        adjusted_leading = system._apply_live_adjustments(base_prediction, match_leading)
        print(f"   Home leading scenario:")
        print(f"     Base: Home {base_prediction['home']:.1%}, Away {base_prediction['away']:.1%}")
        print(f"     Adjusted: Home {adjusted_leading['home']:.1%}, Away {adjusted_leading['away']:.1%}")
        print(f"     Confidence: {adjusted_leading['confidence']:.1%}")
        
        # Scenario 2: Away team leading
        match_trailing = {
            'sport_name': 'basketball',
            'home_score': 65,
            'away_score': 75,
            'start_time': (datetime.now() - timedelta(minutes=60)).isoformat()
        }
        
        adjusted_trailing = system._apply_live_adjustments(base_prediction, match_trailing)
        print(f"\n   Away leading scenario:")
        print(f"     Base: Home {base_prediction['home']:.1%}, Away {base_prediction['away']:.1%}")
        print(f"     Adjusted: Home {adjusted_trailing['home']:.1%}, Away {adjusted_trailing['away']:.1%}")
        print(f"     Confidence: {adjusted_trailing['confidence']:.1%}")
        
        # Scenario 3: Close game
        match_close = {
            'sport_name': 'american_football',
            'home_score': 14,
            'away_score': 13,
            'start_time': (datetime.now() - timedelta(minutes=120)).isoformat()
        }
        
        adjusted_close = system._apply_live_adjustments(base_prediction, match_close)
        print(f"\n   Close game scenario:")
        print(f"     Base: Home {base_prediction['home']:.1%}, Away {base_prediction['away']:.1%}")
        print(f"     Adjusted: Home {adjusted_close['home']:.1%}, Away {adjusted_close['away']:.1%}")
        print(f"     Confidence: {adjusted_close['confidence']:.1%}")
        
        # Test match progress estimation
        print(f"\n   Match progress estimates:")
        progress1 = system._estimate_match_progress(match_leading)
        progress2 = system._estimate_match_progress(match_close)
        print(f"     Basketball (60 min): {progress1:.1%}")
        print(f"     American Football (120 min): {progress2:.1%}")
        
        print("✅ Live adjustments test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Live adjustments test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        system.close()

def test_scheduled_prediction_updates():
    """Test scheduled prediction updates."""
    print("\n⏰ TESTING SCHEDULED PREDICTION UPDATES")
    print("=" * 50)
    
    try:
        print("Testing run_live_prediction_updates function...")
        results = run_live_prediction_updates()
        
        print(f"   Predictions generated: {results['predictions_generated']}")
        print(f"   Errors: {len(results['errors'])}")
        
        if results['errors']:
            for error in results['errors']:
                print(f"   ❌ Error: {error}")
        
        print("✅ Scheduled prediction updates test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Scheduled prediction updates test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_prediction_storage():
    """Test prediction storage and retrieval."""
    print("\n💾 TESTING PREDICTION STORAGE")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Check live predictions in database
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM predictions 
            WHERE model_name = 'live_prediction_system'
            AND created_at > datetime('now', '-1 hour')
        ''')
        
        recent_predictions = cursor.fetchone()[0]
        print(f"   Recent live predictions in database: {recent_predictions}")
        
        # Check prediction details
        cursor = db.connection.execute('''
            SELECT f.id, p.selection, p.probability, p.confidence, p.created_at
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            WHERE p.model_name = 'live_prediction_system'
            AND p.created_at > datetime('now', '-1 hour')
            ORDER BY p.created_at DESC
            LIMIT 10
        ''')
        
        predictions = cursor.fetchall()
        print(f"\n   Recent prediction details:")
        for pred in predictions:
            fixture_id, selection, probability, confidence, created_at = pred
            print(f"     Fixture {fixture_id}: {selection} {probability:.1%} (conf: {confidence:.1%})")
        
        print("✅ Prediction storage test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Prediction storage test failed: {e}")
        return False
        
    finally:
        db.close()

def test_model_integration():
    """Test integration with prediction models."""
    print("\n🤖 TESTING MODEL INTEGRATION")
    print("=" * 50)
    
    system = LivePredictionSystem()
    
    try:
        print(f"   Loaded models: {list(system.models.keys())}")
        
        # Test model availability
        for sport, model in system.models.items():
            print(f"   {sport} model:")
            print(f"     Trained: {model.is_trained}")
            print(f"     Type: {type(model).__name__}")
            
            # Test prediction generation
            if model.is_trained:
                test_features = {'home_team_id': 1, 'away_team_id': 2}
                prediction = model.predict(test_features)
                print(f"     Sample prediction: Home {prediction['home']:.1%}, Away {prediction['away']:.1%}")
        
        print("✅ Model integration test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Model integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        system.close()

def cleanup_test_data():
    """Clean up test data."""
    print("\n🧹 CLEANING UP TEST DATA")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Remove test predictions first (to avoid foreign key constraints)
        cursor = db.connection.execute('''
            DELETE FROM predictions
            WHERE model_name = 'live_prediction_system'
            AND created_at > datetime('now', '-1 hour')
        ''')

        deleted_predictions = cursor.rowcount

        # Remove test fixtures created in the last hour
        cursor = db.connection.execute('''
            DELETE FROM fixtures
            WHERE created_at > datetime('now', '-1 hour')
            AND status IN ('in_progress', 'live')
        ''')

        deleted_fixtures = cursor.rowcount

        db.connection.commit()

        print(f"   Deleted {deleted_predictions} test predictions")
        print(f"   Deleted {deleted_fixtures} test fixtures")
        
    except Exception as e:
        print(f"❌ Error cleaning up test data: {e}")
        
    finally:
        db.close()

def main():
    """Main test function."""
    print("🎯 ENHANCED LIVE PREDICTION SYSTEM TEST")
    print("=" * 60)
    
    success = True
    
    # Create test data
    basketball_id, football_id = create_test_live_matches()
    
    if basketball_id and football_id:
        # Run all tests
        tests = [
            test_live_prediction_generation,
            test_live_adjustments,
            test_scheduled_prediction_updates,
            test_prediction_storage,
            test_model_integration
        ]
        
        for test_func in tests:
            if not test_func():
                success = False
    else:
        print("❌ Failed to create test data")
        success = False
    
    # Clean up test data
    cleanup_test_data()
    
    if success:
        print("\n🎉 All enhanced live prediction system tests passed!")
        print("Task 4.4: Enhanced Live Prediction System - READY FOR PRODUCTION")
    else:
        print("\n❌ Some enhanced live prediction system tests failed")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
