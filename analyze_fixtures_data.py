#!/usr/bin/env python3
"""
Analyze the fixtures table to understand soccer data issues.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def analyze_fixtures_data():
    """Analyze fixtures data in the database."""
    print("🔍 FIXTURES DATA ANALYSIS")
    print("=" * 80)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    try:
        # Check total fixtures
        cursor = db.connection.execute('SELECT COUNT(*) FROM fixtures')
        total_fixtures = cursor.fetchone()[0]
        print(f"📊 Total fixtures: {total_fixtures:,}")
        
        # Check sports breakdown
        print(f"\n🏆 FIXTURES BY SPORT:")
        cursor = db.connection.execute('''
            SELECT s.name, COUNT(*) as count
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            GROUP BY s.name
            ORDER BY count DESC
        ''')
        sports_breakdown = cursor.fetchall()
        for sport, count in sports_breakdown:
            print(f"   {sport}: {count:,} fixtures")
        
        # Focus on soccer fixtures
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer'
        ''')
        soccer_count = cursor.fetchone()[0]
        print(f"\n⚽ Soccer fixtures: {soccer_count:,}")
        
        if soccer_count == 0:
            print("❌ No soccer fixtures found!")
            return
        
        # Check date range for soccer
        cursor = db.connection.execute('''
            SELECT MIN(start_time), MAX(start_time) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer'
        ''')
        min_date, max_date = cursor.fetchone()
        print(f"📅 Soccer date range: {min_date} to {max_date}")
        
        # Check today's date for reference
        today = datetime.now().strftime('%Y-%m-%d')
        print(f"📆 Today's date: {today}")
        
        # Check recent soccer fixtures (last 30 days)
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer' AND start_time >= datetime('now', '-30 days')
        ''')
        recent_count = cursor.fetchone()[0]
        print(f"🕒 Soccer fixtures in last 30 days: {recent_count}")
        
        # Check future soccer fixtures
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer' AND start_time > datetime('now')
        ''')
        future_count = cursor.fetchone()[0]
        print(f"🔮 Future soccer fixtures: {future_count}")
        
        # Sample recent soccer fixtures
        print(f"\n📋 SAMPLE RECENT SOCCER FIXTURES:")
        cursor = db.connection.execute('''
            SELECT f.start_time, h.name as home_team, a.name as away_team, l.name as league, f.status
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            JOIN teams h ON f.home_team_id = h.id
            JOIN teams a ON f.away_team_id = a.id
            LEFT JOIN leagues l ON f.league_id = l.id
            WHERE s.name = 'soccer'
            ORDER BY f.start_time DESC
            LIMIT 10
        ''')
        recent_fixtures = cursor.fetchall()
        for i, row in enumerate(recent_fixtures, 1):
            start_time, home, away, league, status = row
            print(f"   {i}. {start_time} | {home} vs {away} | {league} | {status}")
        
        # Sample future soccer fixtures
        print(f"\n🔮 SAMPLE FUTURE SOCCER FIXTURES:")
        cursor = db.connection.execute('''
            SELECT f.start_time, h.name as home_team, a.name as away_team, l.name as league, f.status
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            JOIN teams h ON f.home_team_id = h.id
            JOIN teams a ON f.away_team_id = a.id
            LEFT JOIN leagues l ON f.league_id = l.id
            WHERE s.name = 'soccer' AND f.start_time > datetime('now')
            ORDER BY f.start_time ASC
            LIMIT 10
        ''')
        future_fixtures = cursor.fetchall()
        if future_fixtures:
            for i, row in enumerate(future_fixtures, 1):
                start_time, home, away, league, status = row
                print(f"   {i}. {start_time} | {home} vs {away} | {league} | {status}")
        else:
            print("   ❌ No future soccer fixtures found")
        
        # Check fixture status distribution
        print(f"\n📈 SOCCER FIXTURE STATUS:")
        cursor = db.connection.execute('''
            SELECT f.status, COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer'
            GROUP BY f.status
            ORDER BY COUNT(*) DESC
        ''')
        statuses = cursor.fetchall()
        for status, count in statuses:
            print(f"   {status or 'NULL'}: {count} fixtures")
        
        # Check for completed vs upcoming
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer' AND (f.home_score IS NOT NULL AND f.away_score IS NOT NULL)
        ''')
        completed_count = cursor.fetchone()[0]
        
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer' AND (f.home_score IS NULL OR f.away_score IS NULL)
        ''')
        upcoming_count = cursor.fetchone()[0]
        
        print(f"\n⚽ SOCCER FIXTURE TYPES:")
        print(f"   Completed (with scores): {completed_count}")
        print(f"   Upcoming (no scores): {upcoming_count}")
        
        # Check leagues
        print(f"\n🏆 SOCCER LEAGUES:")
        cursor = db.connection.execute('''
            SELECT l.name, COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN leagues l ON f.league_id = l.id
            WHERE s.name = 'soccer'
            GROUP BY l.name
            ORDER BY COUNT(*) DESC
        ''')
        leagues = cursor.fetchall()
        for league, count in leagues:
            print(f"   {league or 'Unknown'}: {count} fixtures")
        
        # Check most recent data collection
        cursor = db.connection.execute('''
            SELECT MAX(f.created_at) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'soccer'
        ''')
        last_created = cursor.fetchone()[0]
        print(f"\n🕐 Last soccer data collection: {last_created}")
        
    except Exception as e:
        print(f"❌ Error analyzing fixtures: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

def main():
    """Main analysis function."""
    analyze_fixtures_data()
    
    print(f"\n🎯 DIAGNOSIS")
    print("=" * 50)
    print("The soccer data is stored in the 'fixtures' table, not 'matches'.")
    print("Key issues to investigate:")
    print("1. Are there future fixtures in the database?")
    print("2. What date range does the data cover?")
    print("3. When was data last collected?")
    print("4. What leagues/competitions are included?")

if __name__ == "__main__":
    main()
