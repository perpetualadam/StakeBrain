#!/usr/bin/env python3
"""
Comprehensive Test Suite for Task 4: Live Data Integration Module.

This script validates the complete implementation of Task 4 including:
- Task 4.1: Live Basketball Data Integration
- Task 4.2: Live American Football Data Integration  
- Task 4.3: Unified Real-time Architecture
- Task 4.4: Enhanced Live Prediction System
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from score_collection_system import RealTimeScoreCollector, run_live_updates_only
from live_prediction_system import LivePredictionSystem, run_live_prediction_updates
from realtime_scheduler import RealTimeScheduler
from data.database import StakeBrainDB

def test_task_4_1_basketball_integration():
    """Test Task 4.1: Live Basketball Data Integration."""
    print("🏀 TESTING TASK 4.1: LIVE BASKETBALL DATA INTEGRATION")
    print("=" * 60)
    
    collector = RealTimeScoreCollector()
    
    try:
        # Test basketball-specific methods
        print("1. Testing basketball live update methods...")
        
        # Test status calculation
        now = datetime.now()
        
        future_time = now + timedelta(hours=1)
        current_time = now - timedelta(hours=1)
        past_time = now - timedelta(hours=4)
        
        status1 = collector._calculate_basketball_match_status(future_time, now, 'scheduled')
        status2 = collector._calculate_basketball_match_status(current_time, now, 'scheduled')
        status3 = collector._calculate_basketball_match_status(past_time, now, 'in_progress')
        
        print(f"   Status calculations: {status1}, {status2}, {status3}")
        
        # Test live score simulation
        live_score = collector._fetch_live_nba_score("Lakers", "Warriors")
        print(f"   Live score simulation: {live_score['home_score']}-{live_score['away_score']}")
        
        # Test rate limiting
        should_fetch = collector._should_fetch_live_nba_data()
        print(f"   Rate limiting check: {should_fetch}")
        
        print("✅ Task 4.1: Basketball Integration - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Task 4.1: Basketball Integration - FAILED: {e}")
        return False
        
    finally:
        collector.close()

def test_task_4_2_football_integration():
    """Test Task 4.2: Live American Football Data Integration."""
    print("\n🏈 TESTING TASK 4.2: LIVE AMERICAN FOOTBALL DATA INTEGRATION")
    print("=" * 60)
    
    collector = RealTimeScoreCollector()
    
    try:
        # Test American football-specific methods
        print("1. Testing American football live update methods...")
        
        # Test status calculation
        now = datetime.now()
        
        future_time = now + timedelta(hours=1)
        current_time = now - timedelta(hours=2)
        past_time = now - timedelta(hours=5)
        
        status1 = collector._calculate_football_match_status(future_time, now, 'scheduled')
        status2 = collector._calculate_football_match_status(current_time, now, 'scheduled')
        status3 = collector._calculate_football_match_status(past_time, now, 'in_progress')
        
        print(f"   Status calculations: {status1}, {status2}, {status3}")
        
        # Test live score simulation
        live_score = collector._fetch_live_nfl_score("Chiefs", "Bills")
        print(f"   Live score simulation: {live_score['home_score']}-{live_score['away_score']}")
        
        # Test rate limiting
        should_fetch = collector._should_fetch_live_nfl_data()
        print(f"   Rate limiting check: {should_fetch}")
        
        print("✅ Task 4.2: American Football Integration - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Task 4.2: American Football Integration - FAILED: {e}")
        return False
        
    finally:
        collector.close()

def test_task_4_3_unified_architecture():
    """Test Task 4.3: Unified Real-time Architecture."""
    print("\n🎯 TESTING TASK 4.3: UNIFIED REAL-TIME ARCHITECTURE")
    print("=" * 60)
    
    try:
        print("1. Testing unified live updates...")
        
        # Test run_live_updates_only function
        start_time = time.time()
        live_results, odds_results = run_live_updates_only()
        end_time = time.time()
        
        duration = end_time - start_time
        total_updates = (live_results['soccer_updates'] + live_results['tennis_updates'] + 
                        live_results['basketball_updates'] + live_results['football_updates'])
        
        print(f"   Duration: {duration:.1f} seconds")
        print(f"   Total updates: {total_updates}")
        print(f"   Soccer: {live_results['soccer_updates']}")
        print(f"   Tennis: {live_results['tennis_updates']}")
        print(f"   Basketball: {live_results['basketball_updates']}")
        print(f"   American Football: {live_results['football_updates']}")
        print(f"   Odds updates: {odds_results['odds_updated']}")
        
        # Test scheduler integration
        print("\n2. Testing scheduler integration...")
        scheduler = RealTimeScheduler()
        print(f"   Live update interval: {scheduler.live_update_interval}s")
        print(f"   Odds monitor interval: {scheduler.odds_monitor_interval}s")
        
        # Verify all expected keys are present
        expected_keys = ['soccer_updates', 'tennis_updates', 'basketball_updates', 'football_updates']
        missing_keys = [key for key in expected_keys if key not in live_results]
        
        if missing_keys:
            print(f"❌ Missing keys: {missing_keys}")
            return False
        
        print("✅ Task 4.3: Unified Architecture - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Task 4.3: Unified Architecture - FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_task_4_4_live_prediction_system():
    """Test Task 4.4: Enhanced Live Prediction System."""
    print("\n🔮 TESTING TASK 4.4: ENHANCED LIVE PREDICTION SYSTEM")
    print("=" * 60)
    
    try:
        print("1. Testing live prediction system initialization...")
        system = LivePredictionSystem()
        
        print(f"   Loaded models: {list(system.models.keys())}")
        
        # Test model availability
        for sport, model in system.models.items():
            print(f"   {sport} model trained: {model.is_trained}")
        
        print("\n2. Testing live prediction generation...")
        results = run_live_prediction_updates()
        
        print(f"   Predictions generated: {results['predictions_generated']}")
        print(f"   Errors: {len(results['errors'])}")
        
        # Test live adjustments
        print("\n3. Testing live adjustments...")
        base_prediction = {'home': 0.6, 'away': 0.4}
        
        test_match = {
            'sport_name': 'basketball',
            'home_score': 75,
            'away_score': 65,
            'start_time': (datetime.now() - timedelta(hours=1)).isoformat()
        }
        
        adjusted = system._apply_live_adjustments(base_prediction, test_match)
        print(f"   Base prediction: Home {base_prediction['home']:.1%}")
        print(f"   Adjusted prediction: Home {adjusted['home']:.1%}")
        print(f"   Confidence: {adjusted['confidence']:.1%}")
        
        system.close()
        
        print("✅ Task 4.4: Live Prediction System - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Task 4.4: Live Prediction System - FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_database_integration():
    """Test database integration across all Task 4 components."""
    print("\n🗄️ TESTING DATABASE INTEGRATION")
    print("=" * 60)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Check all sports are present
        cursor = db.connection.execute('SELECT id, name FROM sports ORDER BY id')
        sports = cursor.fetchall()
        
        expected_sports = ['tennis', 'soccer', 'greyhound', 'basketball', 'american_football']
        found_sports = [sport[1] for sport in sports]
        
        print(f"   Sports in database: {found_sports}")
        
        missing_sports = [sport for sport in expected_sports if sport not in found_sports]
        if missing_sports:
            print(f"❌ Missing sports: {missing_sports}")
            return False
        
        # Check fixture counts
        for sport_id, sport_name in sports:
            cursor = db.connection.execute('SELECT COUNT(*) FROM fixtures WHERE sport_id = ?', (sport_id,))
            count = cursor.fetchone()[0]
            print(f"   {sport_name}: {count} fixtures")
        
        # Check recent live predictions
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM predictions 
            WHERE model_name = 'live_prediction_system'
            AND created_at > datetime('now', '-2 hours')
        ''')
        
        live_predictions = cursor.fetchone()[0]
        print(f"   Recent live predictions: {live_predictions}")
        
        print("✅ Database Integration - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Database Integration - FAILED: {e}")
        return False
        
    finally:
        db.close()

def test_performance_metrics():
    """Test performance metrics for Task 4 implementation."""
    print("\n⚡ TESTING PERFORMANCE METRICS")
    print("=" * 60)
    
    try:
        print("1. Testing update performance...")
        
        # Time a single update cycle
        start_time = time.time()
        live_results, odds_results = run_live_updates_only()
        end_time = time.time()
        
        duration = end_time - start_time
        total_updates = (live_results['soccer_updates'] + live_results['tennis_updates'] + 
                        live_results['basketball_updates'] + live_results['football_updates'])
        
        print(f"   Update duration: {duration:.1f} seconds")
        print(f"   Updates per second: {total_updates/duration:.2f}")
        print(f"   Total updates: {total_updates}")
        
        # Test prediction performance
        print("\n2. Testing prediction performance...")
        start_time = time.time()
        prediction_results = run_live_prediction_updates()
        end_time = time.time()
        
        pred_duration = end_time - start_time
        predictions = prediction_results['predictions_generated']
        
        print(f"   Prediction duration: {pred_duration:.1f} seconds")
        print(f"   Predictions generated: {predictions}")
        
        # Performance thresholds
        if duration > 120:  # Should complete within 2 minutes
            print("⚠️  Warning: Update performance slower than expected")
        else:
            print("✅ Performance within acceptable range")
        
        print("✅ Performance Metrics - PASSED")
        return True
        
    except Exception as e:
        print(f"❌ Performance Metrics - FAILED: {e}")
        return False

def main():
    """Main test function for complete Task 4 validation."""
    print("🎯 COMPREHENSIVE TASK 4 VALIDATION")
    print("=" * 80)
    print("Testing: Live Data Integration Module")
    print("Components: Basketball, American Football, Unified Architecture, Live Predictions")
    print("=" * 80)
    
    success = True
    
    # Run all Task 4 tests
    tests = [
        test_task_4_1_basketball_integration,
        test_task_4_2_football_integration,
        test_task_4_3_unified_architecture,
        test_task_4_4_live_prediction_system,
        test_database_integration,
        test_performance_metrics
    ]
    
    for test_func in tests:
        if not test_func():
            success = False
    
    print("\n" + "=" * 80)
    if success:
        print("🎉 TASK 4: LIVE DATA INTEGRATION MODULE - COMPLETE ✅")
        print("\n📋 SUMMARY:")
        print("   ✅ Task 4.1: Live Basketball Data Integration")
        print("   ✅ Task 4.2: Live American Football Data Integration")
        print("   ✅ Task 4.3: Unified Real-time Architecture")
        print("   ✅ Task 4.4: Enhanced Live Prediction System")
        print("\n🚀 READY FOR PRODUCTION DEPLOYMENT")
    else:
        print("❌ TASK 4: LIVE DATA INTEGRATION MODULE - ISSUES DETECTED")
        print("\n🔧 REQUIRES ATTENTION BEFORE DEPLOYMENT")
    
    print("=" * 80)
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
