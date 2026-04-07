#!/usr/bin/env python3
"""
Test Basketball Collectors on Production Database
Tests basketball collectors with production database.
"""

import os
import sys
from data.collectors.nba_data_collector import NBADataCollector
from data.collectors.nba_api_collector import NBAAPICollector

def test_nba_data_collector():
    """Test NBA Data Collector with production database"""
    print("🏀 Testing NBA Data Collector on Production Database...")
    
    try:
        # Initialize collector with production database
        collector = NBADataCollector('data/stakebrain_production.db')
        
        # Run collection
        result = collector.collect_data()
        
        print(f"Collection Success: {result['success']}")
        print(f"Records Collected: {result['records_collected']}")
        print(f"Source: {result['source']}")
        
        if result['success']:
            print("✅ NBA Data Collector test passed")
            return True
        else:
            print("❌ NBA Data Collector test failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with exception: {str(e)}")
        return False

def test_nba_api_collector():
    """Test NBA API Collector with production database"""
    print("\n🏀 Testing NBA API Collector on Production Database...")
    
    try:
        # Initialize collector with production database
        collector = NBAAPICollector('data/stakebrain_production.db')
        
        # Run collection
        result = collector.collect_data()
        
        print(f"Collection Success: {result['success']}")
        print(f"Records Collected: {result['records_collected']}")
        print(f"Source: {result['source']}")
        
        if result['success']:
            print("✅ NBA API Collector test passed")
            return True
        else:
            print("❌ NBA API Collector test failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with exception: {str(e)}")
        return False

def main():
    """Run all basketball collector tests"""
    print("🏀 Testing Basketball Collectors on Production Database")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 2
    
    # Test NBA Data Collector
    if test_nba_data_collector():
        tests_passed += 1
    
    # Test NBA API Collector
    if test_nba_api_collector():
        tests_passed += 1
    
    print("\n" + "=" * 60)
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
