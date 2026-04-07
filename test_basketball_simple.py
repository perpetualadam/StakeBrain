#!/usr/bin/env python3
"""
Simple Basketball Collectors Test
Tests basketball collectors with separate databases to avoid locking issues.
"""

import os
import sys
import tempfile
import shutil
from data.collectors.nba_data_collector import NBADataCollector
from data.collectors.nba_api_collector import NBAAPICollector

def test_nba_data_collector():
    """Test NBA Data Collector with separate database"""
    print("🏀 Testing NBA Data Collector...")
    
    # Create temporary database
    temp_db = tempfile.mktemp(suffix='.db')
    
    try:
        # Copy production database schema
        shutil.copy('data/stakebrain_production.db', temp_db)
        
        # Initialize collector
        collector = NBADataCollector(temp_db)
        
        # Run collection
        result = collector.collect_data()
        
        print(f"✅ Collection Success: {result['success']}")
        print(f"📊 Records Collected: {result['records_collected']}")
        print(f"🔗 Source: {result['source']}")
        
        if result['success']:
            print("✅ NBA Data Collector test passed")
            return True
        else:
            print("❌ NBA Data Collector test failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with exception: {str(e)}")
        return False
    finally:
        # Clean up
        try:
            if os.path.exists(temp_db):
                os.remove(temp_db)
        except:
            pass  # Ignore cleanup errors

def test_nba_api_collector():
    """Test NBA API Collector with separate database"""
    print("\n🏀 Testing NBA API Collector...")
    
    # Create temporary database
    temp_db = tempfile.mktemp(suffix='.db')
    
    try:
        # Copy production database schema
        shutil.copy('data/stakebrain_production.db', temp_db)
        
        # Initialize collector
        collector = NBAAPICollector(temp_db)
        
        # Run collection
        result = collector.collect_data()
        
        print(f"✅ Collection Success: {result['success']}")
        print(f"📊 Records Collected: {result['records_collected']}")
        print(f"🔗 Source: {result['source']}")
        
        if result['success']:
            print("✅ NBA API Collector test passed")
            return True
        else:
            print("❌ NBA API Collector test failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with exception: {str(e)}")
        return False
    finally:
        # Clean up
        try:
            if os.path.exists(temp_db):
                os.remove(temp_db)
        except:
            pass  # Ignore cleanup errors

def main():
    """Run all basketball collector tests"""
    print("🏀 Starting Simple Basketball Collectors Test")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 2
    
    # Test NBA Data Collector
    if test_nba_data_collector():
        tests_passed += 1
    
    # Test NBA API Collector
    if test_nba_api_collector():
        tests_passed += 1
    
    print("\n" + "=" * 50)
    print(f"🏀 Basketball Collectors Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("✅ All basketball collector tests passed!")
        return True
    else:
        print("❌ Some basketball collector tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
