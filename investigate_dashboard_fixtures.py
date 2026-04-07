#!/usr/bin/env python3
"""
Investigate dashboard fixture data issue
"""

from data.database import StakeBrainDB
from datetime import datetime
import sqlite3

def investigate_fixtures():
    """Investigate the fixture data situation."""
    print('DASHBOARD FIXTURE INVESTIGATION')
    print('=' * 50)
    
    # Connect to production database
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check current date/time
    now = datetime.now()
    print(f'Current date/time: {now}')
    
    # Check total fixtures
    cursor = db.connection.execute('SELECT COUNT(*) FROM fixtures')
    total_fixtures = cursor.fetchone()[0]
    print(f'Total fixtures in database: {total_fixtures}')
    
    # Check upcoming fixtures (next 7 days)
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM fixtures 
        WHERE start_time > datetime('now') 
        AND start_time < datetime('now', '+7 days')
        AND status = 'scheduled'
    ''')
    upcoming_count = cursor.fetchone()[0]
    print(f'Upcoming fixtures (next 7 days): {upcoming_count}')
    
    # Check upcoming fixtures (next 30 days)
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM fixtures 
        WHERE start_time > datetime('now') 
        AND start_time < datetime('now', '+30 days')
    ''')
    upcoming_30_count = cursor.fetchone()[0]
    print(f'Upcoming fixtures (next 30 days): {upcoming_30_count}')
    
    # Check fixture date range
    cursor = db.connection.execute('SELECT MIN(start_time), MAX(start_time) FROM fixtures')
    min_date, max_date = cursor.fetchone()
    print(f'Fixture date range: {min_date} to {max_date}')
    
    # Check fixture statuses
    cursor = db.connection.execute('SELECT status, COUNT(*) FROM fixtures GROUP BY status')
    status_counts = cursor.fetchall()
    print(f'Fixture statuses:')
    for status, count in status_counts:
        print(f'   - {status}: {count}')
    
    # Sample upcoming fixtures
    print(f'\nSAMPLE UPCOMING FIXTURES:')
    cursor = db.connection.execute('''
        SELECT f.start_time, h.name as home_team, a.name as away_team, l.name as league, f.status
        FROM fixtures f
        JOIN teams h ON f.home_team_id = h.id
        JOIN teams a ON f.away_team_id = a.id
        LEFT JOIN leagues l ON f.league_id = l.id
        WHERE f.start_time > datetime('now')
        ORDER BY f.start_time ASC
        LIMIT 10
    ''')
    upcoming_fixtures = cursor.fetchall()
    if upcoming_fixtures:
        for i, (start_time, home, away, league, status) in enumerate(upcoming_fixtures, 1):
            print(f'   {i}. {start_time} | {home} vs {away} | {league} | {status}')
    else:
        print('   No upcoming fixtures found')
    
    # Check what the dashboard is actually querying
    print(f'\nDASHBOARD QUERY SIMULATION:')
    
    # This simulates what get_recent_opportunities might be doing
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE f.start_time > datetime('now', '-24 hours')
        AND f.start_time < datetime('now', '+24 hours')
    ''')
    dashboard_fixtures = cursor.fetchone()[0]
    print(f'Fixtures in dashboard time window (last 24h to next 24h): {dashboard_fixtures}')
    
    db.close()

if __name__ == "__main__":
    investigate_fixtures()
