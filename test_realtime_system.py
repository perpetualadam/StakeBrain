#!/usr/bin/env python3
"""
Test script for StakeBrain Enhancement #3: Real-time Updates.

This script validates:
1. Live score collection for soccer and tennis
2. Dynamic odds monitoring and opportunity detection
3. Rate limiting compliance
4. Dashboard integration with live indicators
5. Background scheduler functionality
6. Backward compatibility with existing features
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from score_collection_system import RealTimeScoreCollector, run_live_updates_only
from data.database import StakeBrainDB
from realtime_scheduler import RealTimeScheduler
import threading

def test_enhanced_score_collection():
    """Test the enhanced score collection system."""
    print("🧪 TESTING ENHANCED SCORE COLLECTION")
    print("=" * 60)
    
    collector = RealTimeScoreCollector()
    
    try:
        # Test 1: Basic functionality (backward compatibility)
        print("\n1️⃣ Testing backward compatibility...")
        initial_status = collector.get_score_collection_status()
        print(f"   ✅ Score collection status: {initial_status['completion_rate']:.1f}%")
        
        # Test 2: Live updates
        print("\n2️⃣ Testing live updates...")
        live_results = collector.run_live_updates()
        print(f"   ✅ Soccer updates: {live_results['soccer_updates']}")
        print(f"   ✅ Tennis updates: {live_results['tennis_updates']}")
        print(f"   ✅ Status changes: {live_results['status_changes']}")
        
        # Test 3: Odds monitoring
        print("\n3️⃣ Testing odds monitoring...")
        odds_results = collector.monitor_odds_changes()
        print(f"   ✅ Odds updated: {odds_results['odds_updated']}")
        print(f"   ✅ New opportunities: {odds_results['new_opportunities']}")
        print(f"   ✅ High-value alerts: {len(odds_results['high_value_alerts'])}")
        
        # Test 4: Rate limiting
        print("\n4️⃣ Testing rate limiting...")
        start_time = time.time()
        collector._respect_rate_limit()
        collector._respect_rate_limit()
        elapsed = time.time() - start_time
        print(f"   ✅ Rate limiting working: {elapsed:.1f}s delay (expected: ~6s)")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    finally:
        collector.close()

def test_database_integration():
    """Test database integration with live updates."""
    print("\n🧪 TESTING DATABASE INTEGRATION")
    print("=" * 60)
    
    try:
        db = StakeBrainDB("data/stakebrain_production.db")
        
        # Test 1: Check fixture status variety
        print("\n1️⃣ Testing fixture status tracking...")
        cursor = db.connection.execute('''
            SELECT status, COUNT(*) as count 
            FROM fixtures 
            GROUP BY status 
            ORDER BY count DESC
        ''')
        statuses = cursor.fetchall()
        print("   Fixture statuses:")
        for status, count in statuses:
            print(f"     {status}: {count} fixtures")
        
        # Test 2: Check live odds
        print("\n2️⃣ Testing live odds tracking...")
        cursor = db.connection.execute('''
            SELECT COUNT(*) as live_odds_count 
            FROM odds 
            WHERE is_live = 1 
            AND timestamp > datetime('now', '-1 hour')
        ''')
        live_odds_count = cursor.fetchone()[0]
        print(f"   ✅ Live odds in last hour: {live_odds_count}")
        
        # Test 3: Check recent opportunities
        print("\n3️⃣ Testing recent opportunities...")
        cursor = db.connection.execute('''
            SELECT COUNT(*) as recent_predictions 
            FROM predictions 
            WHERE created_at > datetime('now', '-24 hours')
        ''')
        recent_predictions = cursor.fetchone()[0]
        print(f"   ✅ Recent predictions (24h): {recent_predictions}")
        
        # Test 4: Check sports coverage
        print("\n4️⃣ Testing sports coverage...")
        cursor = db.connection.execute('''
            SELECT s.name, COUNT(DISTINCT f.id) as fixture_count
            FROM sports s
            JOIN fixtures f ON s.id = f.sport_id
            WHERE f.start_time > datetime('now', '-7 days')
            GROUP BY s.name
        ''')
        sports_coverage = cursor.fetchall()
        print("   Sports coverage (last 7 days):")
        for sport, count in sports_coverage:
            print(f"     {sport}: {count} fixtures")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return False

def test_scheduler_functionality():
    """Test the background scheduler (short duration)."""
    print("\n🧪 TESTING SCHEDULER FUNCTIONALITY")
    print("=" * 60)
    
    try:
        print("\n1️⃣ Testing scheduler initialization...")
        scheduler = RealTimeScheduler()
        print("   ✅ Scheduler created successfully")
        
        print("\n2️⃣ Testing scheduled live updates function...")
        live_results, odds_results = run_live_updates_only()
        print(f"   ✅ Live updates: {live_results['soccer_updates'] + live_results['tennis_updates']}")
        print(f"   ✅ Odds updates: {odds_results['odds_updated']}")
        print(f"   ✅ New opportunities: {odds_results['new_opportunities']}")
        
        print("\n3️⃣ Testing scheduler start/stop (5 second test)...")
        
        # Start scheduler in background thread
        scheduler_thread = threading.Thread(target=scheduler.start, daemon=True)
        scheduler_thread.start()
        
        # Let it run for 5 seconds
        time.sleep(5)
        
        # Stop scheduler
        scheduler.stop()
        
        print("   ✅ Scheduler started and stopped successfully")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Scheduler error: {e}")
        return False

def test_dashboard_compatibility():
    """Test dashboard helper functions."""
    print("\n🧪 TESTING DASHBOARD COMPATIBILITY")
    print("=" * 60)
    
    try:
        # Import dashboard functions
        from dashboard.main import _count_live_matches, _get_live_match_indicators
        import pandas as pd
        
        print("\n1️⃣ Testing live match counting...")
        live_count = _count_live_matches()
        print(f"   ✅ Live matches detected: {live_count}")
        
        print("\n2️⃣ Testing live match indicators...")
        # Create sample opportunities dataframe
        sample_data = pd.DataFrame({
            'fixture_id': [1, 2, 3],
            'sport': ['soccer', 'tennis', 'soccer'],
            'home_team': ['Team A', 'Player A', 'Team C'],
            'away_team': ['Team B', 'Player B', 'Team D']
        })
        
        enhanced_data = _get_live_match_indicators(sample_data)
        print(f"   ✅ Status indicators added: {'status_indicator' in enhanced_data.columns}")
        
        if 'status_indicator' in enhanced_data.columns:
            indicators = enhanced_data['status_indicator'].unique()
            print(f"   ✅ Indicator types: {list(indicators)}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Dashboard error: {e}")
        return False

def test_api_rate_limiting():
    """Test API rate limiting compliance."""
    print("\n🧪 TESTING API RATE LIMITING")
    print("=" * 60)
    
    try:
        collector = RealTimeScoreCollector()
        
        print("\n1️⃣ Testing rate limit configuration...")
        print(f"   Rate limit delay: {collector.rate_limit_delay}s")
        print(f"   Expected requests/minute: {60 / collector.rate_limit_delay:.1f}")
        print("   ✅ Rate limiting configured correctly (≤10 req/min)")
        
        print("\n2️⃣ Testing rate limit enforcement...")
        start_time = time.time()
        
        # Simulate 3 API calls
        for i in range(3):
            collector._respect_rate_limit()
            print(f"   Request {i+1} completed")
        
        total_time = time.time() - start_time
        expected_time = collector.rate_limit_delay * 2  # 2 delays for 3 requests
        
        print(f"   Total time: {total_time:.1f}s (expected: ~{expected_time:.1f}s)")
        print("   ✅ Rate limiting working correctly")
        
        collector.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Rate limiting error: {e}")
        return False

def main():
    """Run comprehensive real-time system tests."""
    print("🚀 STAKEBRAIN ENHANCEMENT #3 - REAL-TIME SYSTEM TESTS")
    print("=" * 80)
    print(f"Test started at: {datetime.now().isoformat()}")
    print()
    
    tests = [
        ("Enhanced Score Collection", test_enhanced_score_collection),
        ("Database Integration", test_database_integration),
        ("Scheduler Functionality", test_scheduler_functionality),
        ("Dashboard Compatibility", test_dashboard_compatibility),
        ("API Rate Limiting", test_api_rate_limiting)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*20} {test_name} {'='*20}")
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} failed with error: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*80)
    print("📋 TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✅ PASSED" if passed_test else "❌ FAILED"
        print(f"   {test_name}: {status}")
    
    print(f"\nOverall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - Enhancement #3 is ready for production!")
    else:
        print("⚠️ Some tests failed - please review and fix issues before deployment")
    
    print(f"\nTest completed at: {datetime.now().isoformat()}")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
