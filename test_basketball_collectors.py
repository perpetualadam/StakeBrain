#!/usr/bin/env python3
"""
Test script for basketball data collectors
Tests both NBA data and NBA API collectors
"""

import sys
import os
import sqlite3
import tempfile
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from data.collectors.nba_data_collector import NBADataCollector
from data.collectors.nba_api_collector import NBAAPICollector
from data.collectors.main_collector import MainDataCollector


def setup_test_database(suffix=""):
    """Create a test database with proper schema"""
    test_db_path = f'data/test_basketball_collectors{suffix}.db'
    
    # Remove existing test database
    if os.path.exists(test_db_path):
        os.remove(test_db_path)
    
    # Create new test database with schema
    conn = sqlite3.connect(test_db_path)
    cursor = conn.cursor()
    
    # Create sports table
    cursor.execute('''
        CREATE TABLE sports (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create leagues table
    cursor.execute('''
        CREATE TABLE leagues (
            id INTEGER PRIMARY KEY,
            sport_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            country TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sport_id) REFERENCES sports (id)
        )
    ''')
    
    # Create teams table
    cursor.execute('''
        CREATE TABLE teams (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            sport_id INTEGER NOT NULL,
            league_id INTEGER,
            country TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            data_hash TEXT,
            FOREIGN KEY (sport_id) REFERENCES sports (id),
            FOREIGN KEY (league_id) REFERENCES leagues (id)
        )
    ''')
    
    # Create fixtures table
    cursor.execute('''
        CREATE TABLE fixtures (
            id INTEGER PRIMARY KEY,
            sport_id INTEGER NOT NULL,
            league_id INTEGER,
            home_team_id INTEGER,
            away_team_id INTEGER,
            player1_name TEXT,
            player2_name TEXT,
            event_name TEXT,
            start_time TEXT NOT NULL,
            status TEXT,
            home_score INTEGER,
            away_score INTEGER,
            result TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            data_hash TEXT,
            FOREIGN KEY (sport_id) REFERENCES sports (id),
            FOREIGN KEY (league_id) REFERENCES leagues (id),
            FOREIGN KEY (home_team_id) REFERENCES teams (id),
            FOREIGN KEY (away_team_id) REFERENCES teams (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    
    return test_db_path


def test_nba_data_collector():
    """Test NBA Data Collector"""
    print("🏀 Testing NBA Data Collector...")
    
    test_db_path = setup_test_database("_nba_data")
    
    try:
        collector = NBADataCollector(test_db_path)
        
        # Test data collection
        result = collector.collect_data()
        
        print(f"✅ Collection Success: {result['success']}")
        print(f"📊 Records Collected: {result['records_collected']}")
        print(f"🔗 Source: {result['source']}")
        
        if result['success'] and result['records_collected'] > 0:
            print("✅ NBA Data Collector test passed")
            
            # Check database contents
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM sports WHERE name = 'basketball'")
            basketball_sports = cursor.fetchone()[0]
            print(f"🏀 Basketball sports created: {basketball_sports}")
            
            cursor.execute("SELECT COUNT(*) FROM leagues WHERE name = 'NBA'")
            nba_leagues = cursor.fetchone()[0]
            print(f"🏆 NBA leagues created: {nba_leagues}")
            
            cursor.execute("SELECT COUNT(*) FROM fixtures WHERE sport_id = 4")
            basketball_fixtures = cursor.fetchone()[0]
            print(f"📅 Basketball fixtures created: {basketball_fixtures}")
            
            conn.close()
            
            return True
        else:
            print("❌ NBA Data Collector test failed")
            if 'error' in result:
                print(f"Error: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ NBA Data Collector test failed with exception: {str(e)}")
        return False
    finally:
        # Cleanup
        if os.path.exists(test_db_path):
            os.remove(test_db_path)


def test_nba_api_collector():
    """Test NBA API Collector"""
    print("\n🏀 Testing NBA API Collector...")
    
    test_db_path = setup_test_database("_nba_api")
    
    try:
        collector = NBAAPICollector(test_db_path)
        
        # Test data collection
        result = collector.collect_data()
        
        print(f"✅ Collection Success: {result['success']}")
        print(f"📊 Records Collected: {result['records_collected']}")
        print(f"🔗 Source: {result['source']}")
        
        if result['success'] and result['records_collected'] > 0:
            print("✅ NBA API Collector test passed")
            
            # Check database contents
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM sports WHERE name = 'basketball'")
            basketball_sports = cursor.fetchone()[0]
            print(f"🏀 Basketball sports created: {basketball_sports}")
            
            cursor.execute("SELECT COUNT(*) FROM leagues WHERE name = 'NBA'")
            nba_leagues = cursor.fetchone()[0]
            print(f"🏆 NBA leagues created: {nba_leagues}")
            
            cursor.execute("SELECT COUNT(*) FROM fixtures WHERE sport_id = 4")
            basketball_fixtures = cursor.fetchone()[0]
            print(f"📅 Basketball fixtures created: {basketball_fixtures}")
            
            conn.close()
            
            return True
        else:
            print("❌ NBA API Collector test failed")
            if 'error' in result:
                print(f"Error: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ NBA API Collector test failed with exception: {str(e)}")
        return False
    finally:
        # Cleanup
        if os.path.exists(test_db_path):
            os.remove(test_db_path)


def test_main_collector_integration():
    """Test basketball collectors integration with main collector"""
    print("\n🔧 Testing Main Collector Integration...")
    
    test_db_path = setup_test_database("_main_integration")
    
    try:
        collector = MainDataCollector(test_db_path)
        
        # Test that basketball collectors are available
        available_collectors = list(collector.collectors.keys())
        print(f"📋 Available collectors: {available_collectors}")
        
        basketball_collectors = ['nba_data', 'nba_api']
        missing_collectors = [c for c in basketball_collectors if c not in available_collectors]
        
        if missing_collectors:
            print(f"❌ Missing basketball collectors: {missing_collectors}")
            return False
        
        print("✅ All basketball collectors are available in main collector")
        
        # Test running basketball collectors
        results = collector.run_all_collectors(basketball_collectors)
        
        print(f"✅ Basketball collection success: {results['success']}")
        
        if results['success']:
            for collector_name in basketball_collectors:
                if collector_name in results['results']:
                    stats = results['results'][collector_name]['statistics']
                    print(f"📊 {collector_name}: {stats['records_inserted']} records inserted")
        
        return results['success']
        
    except Exception as e:
        print(f"❌ Main collector integration test failed: {str(e)}")
        return False
    finally:
        # Cleanup
        if os.path.exists(test_db_path):
            os.remove(test_db_path)


def main():
    """Run all basketball collector tests"""
    print("🏀 Starting Basketball Collectors Test Suite")
    print("=" * 50)
    
    tests = [
        test_nba_data_collector,
        test_nba_api_collector,
        test_main_collector_integration
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    print("\n" + "=" * 50)
    print(f"🏀 Basketball Collectors Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All basketball collector tests passed!")
        return True
    else:
        print("❌ Some basketball collector tests failed!")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
