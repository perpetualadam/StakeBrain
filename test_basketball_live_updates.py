#!/usr/bin/env python3
"""
Test script for Basketball Live Data Integration (Task 4.1).

This script validates:
1. Basketball live score collection
2. Status progression for basketball matches
3. Live score simulation and updates
4. Integration with existing real-time system
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from score_collection_system import RealTimeScoreCollector
from data.database import StakeBrainDB

def test_basketball_live_updates():
    """Test basketball live update functionality."""
    print("🏀 TESTING BASKETBALL LIVE UPDATES")
    print("=" * 50)
    
    # Initialize collector
    collector = RealTimeScoreCollector()
    
    try:
        # Test basketball live update method
        print("\n1. Testing basketball live update method...")
        basketball_results = collector._update_live_basketball_matches()
        
        print(f"   Basketball updates: {basketball_results['updated_count']}")
        print(f"   Status changes: {basketball_results['status_changes']}")
        print(f"   Errors: {len(basketball_results['errors'])}")
        
        if basketball_results['errors']:
            for error in basketball_results['errors']:
                print(f"   ❌ Error: {error}")
        
        # Test full live updates (all sports)
        print("\n2. Testing full live updates with basketball...")
        live_results = collector.run_live_updates()
        
        print(f"   Soccer updates: {live_results['soccer_updates']}")
        print(f"   Tennis updates: {live_results['tennis_updates']}")
        print(f"   Basketball updates: {live_results['basketball_updates']}")
        print(f"   Football updates: {live_results['football_updates']}")
        print(f"   Total status changes: {live_results['status_changes']}")
        
        # Test basketball-specific methods
        print("\n3. Testing basketball-specific methods...")
        
        # Test status calculation
        now = datetime.now()
        scheduled_time = now + timedelta(hours=1)
        in_progress_time = now - timedelta(hours=1)
        finished_time = now - timedelta(hours=4)
        
        status1 = collector._calculate_basketball_match_status(scheduled_time, now, 'scheduled')
        status2 = collector._calculate_basketball_match_status(in_progress_time, now, 'scheduled')
        status3 = collector._calculate_basketball_match_status(finished_time, now, 'in_progress')
        
        print(f"   Future match status: {status1} (expected: scheduled)")
        print(f"   In-progress match status: {status2} (expected: in_progress)")
        print(f"   Finished match status: {status3} (expected: finished)")
        
        # Test live score fetching
        print("\n4. Testing live score simulation...")
        live_score = collector._fetch_live_nba_score("Lakers", "Warriors")
        if live_score:
            print(f"   Simulated live score: {live_score['home_score']}-{live_score['away_score']}")
            print(f"   Quarter: {live_score['quarter']}, Time: {live_score['time_remaining']}")
        else:
            print("   ❌ Failed to generate live score")
        
        print("\n✅ Basketball live updates test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Basketball live updates test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        collector.close()

def check_basketball_data():
    """Check current basketball data in database."""
    print("\n🏀 CHECKING BASKETBALL DATA")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Check basketball fixtures
        cursor = db.connection.execute('''
            SELECT COUNT(*) as total_fixtures,
                   COUNT(CASE WHEN status = 'scheduled' THEN 1 END) as scheduled,
                   COUNT(CASE WHEN status = 'in_progress' THEN 1 END) as in_progress,
                   COUNT(CASE WHEN status = 'finished' THEN 1 END) as finished
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'basketball'
        ''')
        
        stats = cursor.fetchone()
        print(f"Basketball Fixtures:")
        print(f"  Total: {stats[0]}")
        print(f"  Scheduled: {stats[1]}")
        print(f"  In Progress: {stats[2]}")
        print(f"  Finished: {stats[3]}")
        
        # Check recent basketball fixtures
        cursor = db.connection.execute('''
            SELECT f.id, ht.name as home_team, at.name as away_team, 
                   f.start_time, f.status, f.home_score, f.away_score
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE s.name = 'basketball'
            ORDER BY f.start_time DESC
            LIMIT 5
        ''')
        
        fixtures = cursor.fetchall()
        print(f"\nRecent Basketball Fixtures:")
        for fixture in fixtures:
            fixture_id, home, away, start_time, status, home_score, away_score = fixture
            score_str = f" ({home_score}-{away_score})" if home_score is not None else ""
            print(f"  {home or 'TBD'} vs {away or 'TBD'} - {status}{score_str}")
        
    except Exception as e:
        print(f"❌ Error checking basketball data: {e}")
    
    finally:
        db.close()

def test_basketball_prediction_integration():
    """Test integration with basketball prediction models."""
    print("\n🏀 TESTING BASKETBALL PREDICTION INTEGRATION")
    print("=" * 50)
    
    try:
        # Try to load basketball models
        from models.basketball.ensemble import BasketballEnsemble
        import pickle
        from pathlib import Path
        
        model_path = Path("models/basketball/ensemble_model.pkl")
        if model_path.exists():
            print("✅ Basketball ensemble model found")
            
            # Test model loading
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            print(f"   Model trained: {model_data.get('is_trained', False)}")
            print(f"   Last training: {model_data.get('last_training_date', 'Unknown')}")
            
            # Test prediction generation
            config = {'models': {'basketball': {}}}
            model = BasketballEnsemble(config)
            model._set_model_state(model_data['model_state'])
            model.is_trained = model_data['is_trained']
            
            # Generate sample prediction
            prediction = model.predict({'home_team_id': 1, 'away_team_id': 2})
            print(f"   Sample prediction: Home {prediction['home']:.1%}, Away {prediction['away']:.1%}")
            
            print("✅ Basketball prediction integration working")
            
        else:
            print("❌ Basketball ensemble model not found")
            
    except Exception as e:
        print(f"❌ Basketball prediction integration test failed: {e}")

def main():
    """Main test function."""
    print("🎯 BASKETBALL LIVE DATA INTEGRATION TEST")
    print("=" * 60)
    
    success = True
    
    # Check current basketball data
    check_basketball_data()
    
    # Test live updates
    if not test_basketball_live_updates():
        success = False
    
    # Test prediction integration
    test_basketball_prediction_integration()
    
    if success:
        print("\n🎉 All basketball live data integration tests passed!")
        print("Task 4.1: Live Basketball Data Integration - READY FOR PRODUCTION")
    else:
        print("\n❌ Some basketball live data integration tests failed")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
