#!/usr/bin/env python3
"""
Test American Football Data Collectors for StakeBrain
Tests NFL data collection from nflverse/nflverse-data and hvpkod/NFL-Data repositories
"""

import sys
import os
import sqlite3
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

from data.collectors.nfl_data_collector import NFLDataCollector
from data.collectors.nfl_fantasy_collector import NFLFantasyCollector

def test_nfl_data_collector():
    """Test NFL Data Collector"""
    print("\n🏈 Testing NFL Data Collector (nflverse/nflverse-data)")
    print("=" * 60)
    
    try:
        # Initialize collector
        collector = NFLDataCollector('data/stakebrain_production.db')
        print("✅ NFL Data Collector initialized successfully")
        
        # Test data collection
        print("📊 Starting data collection...")
        result = collector.collect_data()
        
        if result['success']:
            print(f"✅ Collection successful!")
            print(f"📈 Records collected: {result['records_collected']}")
            print(f"🏷️  Source: {result['source']}")
            print(f"📝 Attribution: {result['attribution']}")
        else:
            print(f"❌ Collection failed: {result.get('error', 'Unknown error')}")
            return False
        
        return True
        
    except Exception as e:
        print(f"💥 NFL Data Collector test failed: {str(e)}")
        return False

def test_nfl_fantasy_collector():
    """Test NFL Fantasy Collector"""
    print("\n🏈 Testing NFL Fantasy Collector (hvpkod/NFL-Data)")
    print("=" * 60)
    
    try:
        # Initialize collector
        collector = NFLFantasyCollector('data/stakebrain_production.db')
        print("✅ NFL Fantasy Collector initialized successfully")
        
        # Test data collection
        print("📊 Starting data collection...")
        result = collector.collect_data()
        
        if result['success']:
            print(f"✅ Collection successful!")
            print(f"📈 Records collected: {result['records_collected']}")
            print(f"🏷️  Source: {result['source']}")
            print(f"📝 Attribution: {result['attribution']}")
        else:
            print(f"❌ Collection failed: {result.get('error', 'Unknown error')}")
            return False
        
        return True
        
    except Exception as e:
        print(f"💥 NFL Fantasy Collector test failed: {str(e)}")
        return False

def check_database_state():
    """Check the current state of American football data in database"""
    print("\n📊 Checking Database State")
    print("=" * 40)
    
    try:
        conn = sqlite3.connect('data/stakebrain_production.db')
        cursor = conn.cursor()
        
        # Check sports
        cursor.execute("SELECT id, name FROM sports WHERE id = 5 OR name = 'american_football'")
        sports = cursor.fetchall()
        print(f"🏈 American Football Sports: {len(sports)}")
        for sport in sports:
            print(f"  - ID: {sport[0]}, Name: {sport[1]}")
        
        # Check leagues
        cursor.execute("SELECT id, name, country FROM leagues WHERE sport_id = 5")
        leagues = cursor.fetchall()
        print(f"🏆 NFL Leagues: {len(leagues)}")
        for league in leagues:
            print(f"  - ID: {league[0]}, Name: {league[1]}, Country: {league[2]}")
        
        # Check fixtures
        cursor.execute("SELECT COUNT(*) FROM fixtures WHERE sport_id = 5")
        fixture_count = cursor.fetchone()[0]
        print(f"🏈 American Football Fixtures: {fixture_count}")
        
        if fixture_count > 0:
            # Show sample fixtures
            cursor.execute("""
                SELECT id, home_team_name, away_team_name, start_time, status, result 
                FROM fixtures 
                WHERE sport_id = 5 
                LIMIT 5
            """)
            fixtures = cursor.fetchall()
            print("📋 Sample Fixtures:")
            for fixture in fixtures:
                print(f"  - {fixture[1]} vs {fixture[2]} ({fixture[4]}) - {fixture[5]}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Database check failed: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🏈 StakeBrain American Football Collectors Test Suite")
    print("=" * 60)
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check initial database state
    print("\n📊 Initial Database State Check")
    check_database_state()
    
    # Test collectors
    tests_passed = 0
    total_tests = 2
    
    # Test NFL Data Collector
    if test_nfl_data_collector():
        tests_passed += 1
    
    # Test NFL Fantasy Collector  
    if test_nfl_fantasy_collector():
        tests_passed += 1
    
    # Check final database state
    print("\n📊 Final Database State Check")
    check_database_state()
    
    # Summary
    print(f"\n🏁 Test Summary")
    print("=" * 30)
    print(f"✅ Tests passed: {tests_passed}/{total_tests}")
    print(f"❌ Tests failed: {total_tests - tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("\n🎉 All American football collector tests passed!")
        print("🏈 Ready for production NFL data collection")
        return True
    else:
        print(f"\n⚠️  {total_tests - tests_passed} test(s) failed")
        print("🔧 Please check the error messages above")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
