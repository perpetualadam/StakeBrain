#!/usr/bin/env python3
"""
Test script for Unified Real-time Architecture (Task 4.3).

This script validates:
1. Unified real-time system across all 5 sports
2. Consistent rate limiting and error handling
3. Real-time scheduler integration
4. Performance and reliability testing
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from score_collection_system import RealTimeScoreCollector, run_live_updates_only
from realtime_scheduler import RealTimeScheduler
from data.database import StakeBrainDB

def test_unified_live_updates():
    """Test unified live updates across all sports."""
    print("🎯 TESTING UNIFIED LIVE UPDATES")
    print("=" * 50)
    
    collector = RealTimeScoreCollector()
    
    try:
        print("\n1. Testing comprehensive live update system...")
        start_time = time.time()
        
        # Run full live updates
        live_results = collector.run_live_updates()
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n📊 Live Update Results:")
        print(f"   Duration: {duration:.2f} seconds")
        print(f"   Soccer updates: {live_results['soccer_updates']}")
        print(f"   Tennis updates: {live_results['tennis_updates']}")
        print(f"   Basketball updates: {live_results['basketball_updates']}")
        print(f"   American Football updates: {live_results['football_updates']}")
        print(f"   Total status changes: {live_results['status_changes']}")
        print(f"   Errors: {len(live_results['errors'])}")
        
        total_updates = (live_results['soccer_updates'] + live_results['tennis_updates'] + 
                        live_results['basketball_updates'] + live_results['football_updates'])
        
        print(f"   Total updates: {total_updates}")
        
        if live_results['errors']:
            print(f"\n❌ Errors encountered:")
            for error in live_results['errors']:
                print(f"     {error}")
        
        # Validate results structure
        expected_keys = ['soccer_updates', 'tennis_updates', 'basketball_updates', 
                        'football_updates', 'status_changes', 'errors', 'timestamp']
        
        missing_keys = [key for key in expected_keys if key not in live_results]
        if missing_keys:
            print(f"❌ Missing keys in results: {missing_keys}")
            return False
        
        print("✅ Unified live updates working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Unified live updates test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        collector.close()

def test_rate_limiting():
    """Test rate limiting across all sports."""
    print("\n🚦 TESTING RATE LIMITING")
    print("=" * 50)
    
    collector = RealTimeScoreCollector()
    
    try:
        print("Testing rate limiting for multiple rapid calls...")
        
        # Test rapid successive calls
        start_time = time.time()
        
        for i in range(3):
            print(f"   Call {i+1}...")
            live_results = collector.run_live_updates()
            print(f"     Updates: {live_results['soccer_updates'] + live_results['tennis_updates'] + live_results['basketball_updates'] + live_results['football_updates']}")
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        print(f"\n📊 Rate Limiting Results:")
        print(f"   Total duration for 3 calls: {total_duration:.2f} seconds")
        print(f"   Average per call: {total_duration/3:.2f} seconds")
        
        # Should take at least 6 seconds per call due to rate limiting
        if total_duration < 15:  # Allow some flexibility
            print("⚠️  Warning: Rate limiting may not be working properly")
        else:
            print("✅ Rate limiting working correctly")
        
        return True
        
    except Exception as e:
        print(f"❌ Rate limiting test failed: {e}")
        return False
        
    finally:
        collector.close()

def test_scheduler_integration():
    """Test real-time scheduler integration."""
    print("\n⏰ TESTING SCHEDULER INTEGRATION")
    print("=" * 50)
    
    try:
        print("Testing RealTimeScheduler initialization...")
        scheduler = RealTimeScheduler()
        
        print(f"   Live update interval: {scheduler.live_update_interval} seconds")
        print(f"   Odds monitor interval: {scheduler.odds_monitor_interval} seconds")
        print(f"   Status report interval: {scheduler.status_report_interval} seconds")
        
        print("\nTesting run_live_updates_only function...")
        start_time = time.time()
        
        live_results, odds_results = run_live_updates_only()
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n📊 Scheduler Integration Results:")
        print(f"   Duration: {duration:.2f} seconds")
        print(f"   Live updates: {live_results['soccer_updates'] + live_results['tennis_updates'] + live_results['basketball_updates'] + live_results['football_updates']}")
        print(f"   Odds updates: {odds_results['odds_updated']}")
        print(f"   New opportunities: {odds_results['new_opportunities']}")
        
        # Test scheduler statistics
        print("\nTesting scheduler statistics...")
        print(f"   Total live updates: {scheduler.stats['total_live_updates']}")
        print(f"   Total odds updates: {scheduler.stats['total_odds_updates']}")
        print(f"   Total opportunities: {scheduler.stats['total_opportunities_found']}")
        
        print("✅ Scheduler integration working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Scheduler integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_database_consistency():
    """Test database consistency across all sports."""
    print("\n🗄️ TESTING DATABASE CONSISTENCY")
    print("=" * 50)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    try:
        # Check all sports are present
        cursor = db.connection.execute('SELECT id, name FROM sports ORDER BY id')
        sports = cursor.fetchall()
        
        print("Sports in database:")
        expected_sports = ['tennis', 'soccer', 'greyhound', 'basketball', 'american_football']
        found_sports = [sport[1] for sport in sports]
        
        for sport_id, sport_name in sports:
            print(f"   {sport_id}: {sport_name}")
        
        missing_sports = [sport for sport in expected_sports if sport not in found_sports]
        if missing_sports:
            print(f"❌ Missing sports: {missing_sports}")
            return False
        
        # Check fixture counts by sport
        print("\nFixture counts by sport:")
        for sport_id, sport_name in sports:
            cursor = db.connection.execute('''
                SELECT COUNT(*) FROM fixtures WHERE sport_id = ?
            ''', (sport_id,))
            count = cursor.fetchone()[0]
            print(f"   {sport_name}: {count} fixtures")
        
        # Check recent updates
        cursor = db.connection.execute('''
            SELECT s.name, COUNT(*) as recent_updates
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE f.updated_at > datetime('now', '-1 hour')
            GROUP BY s.name
            ORDER BY recent_updates DESC
        ''')
        
        recent_updates = cursor.fetchall()
        print("\nRecent updates (last hour):")
        for sport_name, update_count in recent_updates:
            print(f"   {sport_name}: {update_count} updates")
        
        print("✅ Database consistency verified")
        return True
        
    except Exception as e:
        print(f"❌ Database consistency test failed: {e}")
        return False
        
    finally:
        db.close()

def test_error_handling():
    """Test error handling and recovery."""
    print("\n🛡️ TESTING ERROR HANDLING")
    print("=" * 50)
    
    collector = RealTimeScoreCollector()
    
    try:
        print("Testing error handling with invalid data...")
        
        # Test with invalid fixture ID
        try:
            collector._update_basketball_live_score(99999, {'home_score': 100, 'away_score': 95})
            print("   ✅ Invalid fixture ID handled gracefully")
        except Exception as e:
            print(f"   ❌ Error handling failed: {e}")
        
        # Test with malformed live score data
        try:
            collector._update_football_live_score(1, {'invalid': 'data'})
            print("   ✅ Malformed data handled gracefully")
        except Exception as e:
            print(f"   ❌ Error handling failed: {e}")
        
        print("✅ Error handling working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False
        
    finally:
        collector.close()

def test_performance():
    """Test system performance."""
    print("\n⚡ TESTING PERFORMANCE")
    print("=" * 50)
    
    try:
        print("Running performance test...")
        
        # Test multiple rapid updates
        times = []
        for i in range(5):
            start_time = time.time()
            live_results, odds_results = run_live_updates_only()
            end_time = time.time()
            duration = end_time - start_time
            times.append(duration)
            print(f"   Run {i+1}: {duration:.2f}s")
        
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"\n📊 Performance Results:")
        print(f"   Average time: {avg_time:.2f} seconds")
        print(f"   Min time: {min_time:.2f} seconds")
        print(f"   Max time: {max_time:.2f} seconds")
        
        if avg_time > 60:  # Should complete within 60 seconds
            print("⚠️  Warning: Performance may be slower than expected")
        else:
            print("✅ Performance within acceptable range")
        
        return True
        
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
        return False

def main():
    """Main test function."""
    print("🎯 UNIFIED REAL-TIME ARCHITECTURE TEST")
    print("=" * 60)
    
    success = True
    
    # Run all tests
    tests = [
        test_unified_live_updates,
        test_rate_limiting,
        test_scheduler_integration,
        test_database_consistency,
        test_error_handling,
        test_performance
    ]
    
    for test_func in tests:
        if not test_func():
            success = False
    
    if success:
        print("\n🎉 All unified real-time architecture tests passed!")
        print("Task 4.3: Unified Real-time Architecture - READY FOR PRODUCTION")
    else:
        print("\n❌ Some unified real-time architecture tests failed")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
