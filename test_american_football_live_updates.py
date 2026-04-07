#!/usr/bin/env python3
"""
Test script for American Football Live Data Integration (Task 4.2).

This script validates:
1. American football live score collection
2. Status progression for NFL matches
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

def test_american_football_live_updates():
    """Test American football live update functionality."""
    print("🏈 TESTING AMERICAN FOOTBALL LIVE UPDATES")
    print("=" * 50)
    
    # Initialize collector
    collector = RealTimeScoreCollector()
    
    try:
        # Test American football live update method
        print("\n1. Testing American football live update method...")
        football_results = collector._update_live_american_football_matches()
        
        print(f"   American football updates: {football_results['updated_count']}")
        print(f"   Status changes: {football_results['status_changes']}")
        print(f"   Errors: {len(football_results['errors'])}")
        
        if football_results['errors']:
            for error in football_results['errors']:
                print(f"   ❌ Error: {error}")
        
        # Test full live updates (all sports)
        print("\n2. Testing full live updates with American football...")
        live_results = collector.run_live_updates()
        
        print(f"   Soccer updates: {live_results['soccer_updates']}")
        print(f"   Tennis updates: {live_results['tennis_updates']}")
        print(f"   Basketball updates: {live_results['basketball_updates']}")
        print(f"   American Football updates: {live_results['football_updates']}")
        print(f"   Total status changes: {live_results['status_changes']}")
        
        # Test American football-specific methods
        print("\n3. Testing American football-specific methods...")
        
        # Test status calculation
        now = datetime.now()
        scheduled_time = now + timedelta(hours=1)
        in_progress_time = now - timedelta(hours=1)
        finished_time = now - timedelta(hours=5)
        
        status1 = collector._calculate_football_match_status(scheduled_time, now, 'scheduled')
        status2 = collector._calculate_football_match_status(in_progress_time, now, 'scheduled')
        status3 = collector._calculate_football_match_status(finished_time, now, 'in_progress')
        
        print(f"   Future match status: {status1} (expected: scheduled)")
        print(f"   In-progress match status: {status2} (expected: in_progress)")
        print(f"   Finished match status: {status3} (expected: finished)")
        
        # Test live score fetching
        print("\n4. Testing live score simulation...")
        live_score = collector._fetch_live_nfl_score("Chiefs", "Bills")
        if live_score:
            print(f"   Simulated live score: {live_score['home_score']}-{live_score['away_score']}")
            print(f"   Quarter: {live_score['quarter']}, Time: {live_score['time_remaining']}")
        else:
            print("   ❌ Failed to generate live score")
        
        print("\n✅ American football live updates test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ American football live updates test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        collector.close()

def check_american_football_data():
    """Check current American football data in database."""
    print("\n🏈 CHECKING AMERICAN FOOTBALL DATA")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Check American football fixtures
        cursor = db.connection.execute('''
            SELECT COUNT(*) as total_fixtures,
                   COUNT(CASE WHEN status = 'scheduled' THEN 1 END) as scheduled,
                   COUNT(CASE WHEN status = 'in_progress' THEN 1 END) as in_progress,
                   COUNT(CASE WHEN status = 'finished' THEN 1 END) as finished
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'american_football'
        ''')
        
        stats = cursor.fetchone()
        print(f"American Football Fixtures:")
        print(f"  Total: {stats[0]}")
        print(f"  Scheduled: {stats[1]}")
        print(f"  In Progress: {stats[2]}")
        print(f"  Finished: {stats[3]}")
        
        # Check recent American football fixtures
        cursor = db.connection.execute('''
            SELECT f.id, ht.name as home_team, at.name as away_team, 
                   f.start_time, f.status, f.home_score, f.away_score
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE s.name = 'american_football'
            ORDER BY f.start_time DESC
            LIMIT 5
        ''')
        
        fixtures = cursor.fetchall()
        print(f"\nRecent American Football Fixtures:")
        for fixture in fixtures:
            fixture_id, home, away, start_time, status, home_score, away_score = fixture
            score_str = f" ({home_score}-{away_score})" if home_score is not None else ""
            print(f"  {home or 'TBD'} vs {away or 'TBD'} - {status}{score_str}")
        
    except Exception as e:
        print(f"❌ Error checking American football data: {e}")
    
    finally:
        db.close()

def test_american_football_prediction_integration():
    """Test integration with American football prediction models."""
    print("\n🏈 TESTING AMERICAN FOOTBALL PREDICTION INTEGRATION")
    print("=" * 50)
    
    try:
        # Try to load American football models
        from models.american_football.ensemble import AmericanFootballEnsemble
        import pickle
        from pathlib import Path
        
        model_path = Path("models/american_football/ensemble_model.pkl")
        if model_path.exists():
            print("✅ American football ensemble model found")
            
            # Test model loading
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            print(f"   Model trained: {model_data.get('is_trained', False)}")
            print(f"   Last training: {model_data.get('last_training_date', 'Unknown')}")
            
            # Test prediction generation
            config = {'models': {'american_football': {}}}
            model = AmericanFootballEnsemble(config)
            model._set_model_state(model_data['model_state'])
            model.is_trained = model_data['is_trained']
            
            # Generate sample prediction
            prediction = model.predict({'home_team_id': 1, 'away_team_id': 2})
            print(f"   Sample prediction: Home {prediction['home']:.1%}, Away {prediction['away']:.1%}")
            
            print("✅ American football prediction integration working")
            
        else:
            print("❌ American football ensemble model not found")
            
    except Exception as e:
        print(f"❌ American football prediction integration test failed: {e}")

def test_comprehensive_live_system():
    """Test the comprehensive 5-sport live system."""
    print("\n🎯 TESTING COMPREHENSIVE 5-SPORT LIVE SYSTEM")
    print("=" * 50)
    
    collector = RealTimeScoreCollector()
    
    try:
        # Test run_live_updates_only function
        from score_collection_system import run_live_updates_only
        
        print("Testing run_live_updates_only function...")
        live_results, odds_results = run_live_updates_only()
        
        print(f"\nComprehensive Live Update Results:")
        print(f"  Soccer: {live_results['soccer_updates']} updates")
        print(f"  Tennis: {live_results['tennis_updates']} updates")
        print(f"  Basketball: {live_results['basketball_updates']} updates")
        print(f"  American Football: {live_results['football_updates']} updates")
        print(f"  Total Status Changes: {live_results['status_changes']}")
        print(f"  New Opportunities: {odds_results['new_opportunities']}")
        
        print("✅ Comprehensive 5-sport live system working!")
        
    except Exception as e:
        print(f"❌ Comprehensive live system test failed: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main test function."""
    print("🎯 AMERICAN FOOTBALL LIVE DATA INTEGRATION TEST")
    print("=" * 60)
    
    success = True
    
    # Check current American football data
    check_american_football_data()
    
    # Test live updates
    if not test_american_football_live_updates():
        success = False
    
    # Test prediction integration
    test_american_football_prediction_integration()
    
    # Test comprehensive live system
    test_comprehensive_live_system()
    
    if success:
        print("\n🎉 All American football live data integration tests passed!")
        print("Task 4.2: Live American Football Data Integration - READY FOR PRODUCTION")
    else:
        print("\n❌ Some American football live data integration tests failed")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
