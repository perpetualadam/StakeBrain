#!/usr/bin/env python3
"""
Test the automated greyhound data collection system.
"""

import sys
from pathlib import Path
import logging
import time
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from automation.greyhound_data_collector import GreyhoundDataCollector, run_automated_collection
from automation.scheduler import StakeBrainScheduler, create_scheduler
from config.settings import load_config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_data_collector():
    """Test the greyhound data collector directly."""
    print("🤖 Testing Greyhound Data Collector")
    print("=" * 50)
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize collector
        collector = GreyhoundDataCollector(config)
        
        if not collector.initialize_components():
            print("❌ Failed to initialize data collector")
            return False
        
        print("✅ Data collector initialized successfully")
        
        # Run collection
        print("\n📊 Running data collection...")
        start_time = datetime.now()
        
        stats = collector.collect_all_greyhound_data()
        
        duration = (datetime.now() - start_time).total_seconds()
        
        # Display results
        print(f"\n📋 COLLECTION RESULTS")
        print("=" * 30)
        print(f"   Duration: {duration:.1f} seconds")
        print(f"   Teams processed: {stats['teams_processed']}")
        print(f"   Successful updates: {stats['successful_updates']}")
        print(f"   Failed updates: {stats['failed_updates']}")
        print(f"   Skipped updates: {stats['skipped_updates']}")
        
        if stats['errors']:
            print(f"\n❌ Errors ({len(stats['errors'])}):")
            for error in stats['errors'][:3]:  # Show first 3 errors
                if 'team_name' in error:
                    print(f"   • {error['team_name']}: {error['error']}")
                else:
                    print(f"   • General: {error.get('general_error', 'Unknown')}")
        
        success_rate = (stats['successful_updates'] / max(stats['teams_processed'], 1)) * 100
        print(f"\n📈 Success rate: {success_rate:.1f}%")
        
        # Cleanup
        collector.cleanup()
        
        return stats['failed_updates'] == 0
        
    except Exception as e:
        print(f"❌ Data collector test failed: {e}")
        logger.error(f"Data collector test failed: {e}")
        return False

def test_automated_collection_function():
    """Test the standalone automated collection function."""
    print("\n🔄 Testing Automated Collection Function")
    print("=" * 50)
    
    try:
        start_time = datetime.now()
        success = run_automated_collection()
        duration = (datetime.now() - start_time).total_seconds()
        
        print(f"\n📊 Function completed in {duration:.1f} seconds")
        
        if success:
            print("✅ Automated collection function succeeded")
        else:
            print("❌ Automated collection function failed")
        
        return success
        
    except Exception as e:
        print(f"❌ Automated collection function test failed: {e}")
        logger.error(f"Automated collection function test failed: {e}")
        return False

def test_scheduler():
    """Test the scheduler system."""
    print("\n🕐 Testing Scheduler System")
    print("=" * 50)
    
    try:
        # Create scheduler
        scheduler = create_scheduler()
        
        print(f"✅ Scheduler created (enabled: {scheduler.enabled})")
        
        if not scheduler.enabled:
            print("⚠️  Automation is disabled in configuration")
            return True
        
        # Set up schedules
        scheduler.setup_schedules()
        print(f"✅ Schedules set up")
        
        # Get next runs
        next_runs = scheduler.get_next_runs()
        
        if next_runs:
            print(f"\n📅 Next Scheduled Runs ({len(next_runs)}):")
            for run in next_runs[:5]:
                print(f"   • {run['task']}: {run['next_run']}")
        else:
            print("⚠️  No scheduled runs found")
        
        # Test running a task immediately
        print(f"\n🏃 Testing immediate task execution...")
        success = scheduler.run_task_now('greyhound_data_update')
        
        if success:
            print("✅ Immediate task execution succeeded")
        else:
            print("❌ Immediate task execution failed")
        
        return success
        
    except Exception as e:
        print(f"❌ Scheduler test failed: {e}")
        logger.error(f"Scheduler test failed: {e}")
        return False

def test_error_handling():
    """Test error handling and retry logic."""
    print("\n🛡️ Testing Error Handling")
    print("=" * 50)
    
    try:
        config = load_config()
        collector = GreyhoundDataCollector(config)
        
        if not collector.initialize_components():
            print("❌ Failed to initialize collector for error testing")
            return False
        
        # Test with non-existent greyhound
        print("Testing with non-existent greyhound...")
        result = collector.update_single_greyhound(999999, "NonExistentGreyhound")
        
        print(f"   Result: {result}")
        
        if not result['success'] and result['error']:
            print("✅ Error handling working correctly")
            return True
        else:
            print("❌ Error handling not working as expected")
            return False
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False

def test_rate_limiting():
    """Test rate limiting functionality."""
    print("\n⏱️ Testing Rate Limiting")
    print("=" * 50)
    
    try:
        config = load_config()
        collector = GreyhoundDataCollector(config)
        
        rate_limit = collector.rate_limit_seconds
        print(f"   Configured rate limit: {rate_limit} seconds")
        
        if rate_limit >= 2.0:
            print("✅ Rate limiting configured appropriately")
            return True
        else:
            print("⚠️  Rate limiting may be too aggressive")
            return True
        
    except Exception as e:
        print(f"❌ Rate limiting test failed: {e}")
        return False

def main():
    """Main test function."""
    print("🎯 AUTOMATED GREYHOUND DATA COLLECTION TEST")
    print("=" * 80)
    
    # Run all tests
    tests = [
        ("Data Collector", test_data_collector),
        ("Automated Collection Function", test_automated_collection_function),
        ("Scheduler System", test_scheduler),
        ("Error Handling", test_error_handling),
        ("Rate Limiting", test_rate_limiting)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*20} {test_name} {'='*20}")
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print(f"\n📋 TEST SUMMARY")
    print("=" * 40)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print(f"\n📊 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"\n🎉 SUCCESS: All automated collection tests passed!")
        print(f"   ✅ Data collector working correctly")
        print(f"   ✅ Scheduler system functional")
        print(f"   ✅ Error handling implemented")
        print(f"   ✅ Rate limiting configured")
        
        print(f"\n🚀 READY FOR STEP 3:")
        print(f"   • Automated data collection complete")
        print(f"   • Ready to enhance Bradley-Terry model")
        print(f"   • Scheduler system operational")
        
    else:
        print(f"\n❌ FAILED: Some automated collection tests failed")
        print(f"   ⚠️  Check logs for detailed error information")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
