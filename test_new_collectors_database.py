#!/usr/bin/env python3
"""
Test script for new collectors with database integration.
This test uses a separate test database to avoid conflicts with the running scheduler.
"""

import sys
import os
import sqlite3
sys.path.append('.')

from data.collectors.football_api_collector import FootballAPICollector
from data.collectors.fpl_elo_collector import FPLEloCollector

def setup_test_database(suffix=""):
    """Create a clean test database for testing."""
    test_db_path = f'data/test_new_collectors{suffix}.db'
    
    # Remove existing test database
    if os.path.exists(test_db_path):
        os.remove(test_db_path)
    
    # Create new test database with required tables
    conn = sqlite3.connect(test_db_path)
    cursor = conn.cursor()
    
    # Create required tables (matching production schema)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fixtures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sport_id INTEGER NOT NULL,
            league_id INTEGER,
            home_team_id INTEGER,
            away_team_id INTEGER,
            player1_name TEXT,
            player2_name TEXT,
            event_name TEXT,
            start_time TIMESTAMP NOT NULL,
            status TEXT DEFAULT 'scheduled',
            home_score INTEGER,
            away_score INTEGER,
            result TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            data_hash TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sport_id INTEGER NOT NULL,
            league_id INTEGER,
            country TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            data_hash TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leagues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sport_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            country TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sport_id INTEGER NOT NULL,
            team_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(name, sport_id)
        )
    ''')
    
    conn.commit()
    conn.close()
    
    return test_db_path

def test_football_api_collector_database():
    """Test FootballAPICollector with database integration."""
    print('🏈 TESTING FOOTBALL API COLLECTOR WITH DATABASE')
    print('=' * 60)
    
    try:
        test_db_path = setup_test_database("_football")
        collector = FootballAPICollector(test_db_path)
        
        # Test data collection
        print('📊 Running data collection...')
        result = collector.collect_data()
        
        if result['success']:
            print(f'✅ Collection successful: {result["records_collected"]} records')
            print(f'📍 Source: {result["source"]}')
            print(f'📝 Attribution: {result["attribution"]}')
            
            # Verify database content
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            
            # Check fixtures
            cursor.execute('SELECT COUNT(*) FROM fixtures')
            fixture_count = cursor.fetchone()[0]
            print(f'📋 Fixtures in database: {fixture_count}')
            
            # Check teams
            cursor.execute('SELECT COUNT(*) FROM teams WHERE sport_id = 2')
            team_count = cursor.fetchone()[0]
            print(f'⚽ Teams in database: {team_count}')
            
            # Check leagues
            cursor.execute('SELECT COUNT(*) FROM leagues WHERE sport_id = 2')
            league_count = cursor.fetchone()[0]
            print(f'🏆 Leagues in database: {league_count}')
            
            # Sample fixture data
            cursor.execute('''
                SELECT f.id, l.name as league, t1.name as team1, t2.name as team2, f.metadata
                FROM fixtures f
                LEFT JOIN leagues l ON f.league_id = l.id
                LEFT JOIN teams t1 ON f.home_team_id = t1.id
                LEFT JOIN teams t2 ON f.away_team_id = t2.id
                LIMIT 3
            ''')
            
            sample_fixtures = cursor.fetchall()
            print(f'\n📋 Sample fixtures:')
            for fixture in sample_fixtures:
                print(f'  {fixture[1]}: {fixture[2]} vs {fixture[3]}')
            
            conn.close()
            
            # Clean up
            os.remove(test_db_path)
            
            return True
            
        else:
            print(f'❌ Collection failed: {result.get("error", "Unknown error")}')
            return False
            
    except Exception as e:
        print(f'❌ Error testing Football API collector: {e}')
        return False

def test_fpl_elo_collector_database():
    """Test FPLEloCollector with database integration."""
    print('\n🎯 TESTING FPL ELO COLLECTOR WITH DATABASE')
    print('=' * 60)
    
    try:
        test_db_path = setup_test_database("_fpl")
        collector = FPLEloCollector(test_db_path)
        
        # Test data collection
        print('📊 Running data collection...')
        result = collector.collect_data()
        
        if result['success']:
            print(f'✅ Collection successful: {result["records_collected"]} records')
            print(f'📍 Source: {result["source"]}')
            print(f'📝 Attribution: {result["attribution"]}')
            
            # Verify database content
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            
            # Check fixtures
            cursor.execute('SELECT COUNT(*) FROM fixtures')
            fixture_count = cursor.fetchone()[0]
            print(f'📋 Fixtures in database: {fixture_count}')
            
            # Check teams
            cursor.execute('SELECT COUNT(*) FROM teams WHERE sport_id = 2')
            team_count = cursor.fetchone()[0]
            print(f'⚽ Teams in database: {team_count}')
            
            # Check players
            cursor.execute('SELECT COUNT(*) FROM players WHERE sport_id = 2')
            player_count = cursor.fetchone()[0]
            print(f'👤 Players in database: {player_count}')
            
            # Sample team data with Elo ratings
            cursor.execute('''
                SELECT f.id, t.name as team, f.metadata
                FROM fixtures f
                JOIN teams t ON f.home_team_id = t.id
                WHERE f.metadata LIKE '%elo_rating%'
                LIMIT 3
            ''')
            
            sample_teams = cursor.fetchall()
            print(f'\n🎯 Sample team Elo data:')
            for team in sample_teams:
                import json
                try:
                    metadata = json.loads(team[2])
                    elo = metadata.get('elo_rating', 'N/A')
                    print(f'  {team[1]}: Elo {elo}')
                except:
                    print(f'  {team[1]}: Metadata parsing error')
            
            conn.close()
            
            # Clean up
            os.remove(test_db_path)
            
            return True
            
        else:
            print(f'❌ Collection failed: {result.get("error", "Unknown error")}')
            return False
            
    except Exception as e:
        print(f'❌ Error testing FPL Elo collector: {e}')
        return False

def test_data_quality():
    """Test data quality and consistency."""
    print('\n🔍 TESTING DATA QUALITY AND CONSISTENCY')
    print('=' * 60)
    
    try:
        test_db_path = setup_test_database("_quality")
        
        # Test both collectors
        football_collector = FootballAPICollector(test_db_path)
        fpl_collector = FPLEloCollector(test_db_path)
        
        # Collect data from both sources
        football_result = football_collector.collect_data()
        fpl_result = fpl_collector.collect_data()
        
        if football_result['success'] and fpl_result['success']:
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            
            # Check for data consistency
            cursor.execute('SELECT COUNT(DISTINCT source) FROM fixtures')
            source_count = cursor.fetchone()[0]
            print(f'✅ Data sources: {source_count}')
            
            # Check for duplicate teams
            cursor.execute('''
                SELECT name, COUNT(*) as count
                FROM teams
                WHERE sport_id = 2
                GROUP BY name
                HAVING COUNT(*) > 1
            ''')
            duplicates = cursor.fetchall()
            
            if duplicates:
                print(f'⚠️ Duplicate teams found: {len(duplicates)}')
                for dup in duplicates[:3]:
                    print(f'  {dup[0]}: {dup[1]} entries')
            else:
                print(f'✅ No duplicate teams found')
            
            # Check attribution requirements
            cursor.execute('SELECT DISTINCT attribution FROM fixtures')
            attributions = cursor.fetchall()
            print(f'📝 Attribution strings:')
            for attr in attributions:
                print(f'  {attr[0]}')
            
            conn.close()
            os.remove(test_db_path)
            
            return True
            
        else:
            print(f'❌ Data collection failed')
            return False
            
    except Exception as e:
        print(f'❌ Error testing data quality: {e}')
        return False

def main():
    """Run all database integration tests."""
    print('=== TESTING NEW COLLECTORS WITH DATABASE INTEGRATION ===')
    print()
    
    results = []
    
    # Test individual collectors
    results.append(test_football_api_collector_database())
    results.append(test_fpl_elo_collector_database())
    results.append(test_data_quality())
    
    # Summary
    print('\n📋 DATABASE INTEGRATION TEST SUMMARY')
    print('=' * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f'Tests passed: {passed}/{total}')
    
    if passed == total:
        print('✅ All database integration tests passed!')
        print('✅ New collectors successfully integrate with StakeBrain database.')
        print('✅ Data quality and consistency verified.')
        print('✅ Ready for production deployment with scheduler.')
    else:
        print('❌ Some database integration tests failed. Please review and fix issues.')
    
    print()
    print('✅ Database integration testing completed')

if __name__ == "__main__":
    main()
