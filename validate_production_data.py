#!/usr/bin/env python3
"""
Validate production database after GitHub data integration
"""

from data.database import StakeBrainDB
import pandas as pd
from datetime import datetime, timezone

def main():
    print('=== PRODUCTION DATABASE VALIDATION ===')
    db = StakeBrainDB('data/stakebrain_production.db')

    # Check teams table
    teams_query = '''
    SELECT sport_id, COUNT(*) as count 
    FROM teams 
    GROUP BY sport_id 
    ORDER BY sport_id
    '''
    teams_df = pd.read_sql_query(teams_query, db.connection)
    print('\n📊 TEAMS BY SPORT:')
    for _, row in teams_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        print(f'  {sport_name} (ID {row["sport_id"]}): {row["count"]} teams')

    # Check fixtures table
    fixtures_query = '''
    SELECT sport_id, COUNT(*) as count
    FROM fixtures
    GROUP BY sport_id
    ORDER BY sport_id
    '''
    fixtures_df = pd.read_sql_query(fixtures_query, db.connection)
    print('\n📊 FIXTURES BY SPORT:')
    for _, row in fixtures_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        print(f'  {sport_name} (ID {row["sport_id"]}): {row["count"]} fixtures')

    # Check leagues table
    leagues_query = '''
    SELECT l.id, l.name, l.country, COUNT(t.id) as team_count
    FROM leagues l
    LEFT JOIN teams t ON l.id = t.league_id
    GROUP BY l.id, l.name, l.country
    ORDER BY l.name
    '''
    leagues_df = pd.read_sql_query(leagues_query, db.connection)
    print('\n📊 LEAGUES:')
    for _, row in leagues_df.iterrows():
        print(f'  {row["name"]} ({row["country"]}): {row["team_count"]} teams')

    # Check recent fixtures with metadata
    recent_fixtures_query = '''
    SELECT f.id, f.sport_id, f.start_time, f.metadata,
           ht.name as home_team, at.name as away_team,
           f.player1_name, f.player2_name
    FROM fixtures f
    LEFT JOIN teams ht ON f.home_team_id = ht.id
    LEFT JOIN teams at ON f.away_team_id = at.id
    WHERE f.created_at > datetime('now', '-1 hour')
    ORDER BY f.created_at DESC
    LIMIT 10
    '''
    recent_df = pd.read_sql_query(recent_fixtures_query, db.connection)
    print(f'\n📊 RECENT FIXTURES (last hour): {len(recent_df)} fixtures')
    if len(recent_df) > 0:
        for _, row in recent_df.iterrows():
            sport = 'Tennis' if row['sport_id'] == 1 else 'Soccer'
            if row['sport_id'] == 2:  # Soccer
                print(f'  {sport}: {row["home_team"]} vs {row["away_team"]} at {row["start_time"]}')
            else:  # Tennis
                print(f'  {sport}: {row["player1_name"]} vs {row["player2_name"]} at {row["start_time"]}')

    # Check for data_hash field issues
    print('\n📊 DATA QUALITY CHECKS:')

    # Check teams without data_hash
    teams_no_hash = db.connection.execute('SELECT COUNT(*) FROM teams WHERE data_hash IS NULL').fetchone()[0]
    print(f'  Teams without data_hash: {teams_no_hash}')

    # Check fixtures without data_hash
    fixtures_no_hash = db.connection.execute('SELECT COUNT(*) FROM fixtures WHERE data_hash IS NULL').fetchone()[0]
    print(f'  Fixtures without data_hash: {fixtures_no_hash}')

    # Check for GitHub data attribution
    github_fixtures = db.connection.execute('''
        SELECT COUNT(*) FROM fixtures
        WHERE metadata LIKE '%openfootball%' OR metadata LIKE '%JeffSackmann%'
    ''').fetchone()[0]
    print(f'  Fixtures with GitHub attribution: {github_fixtures}')

    db.close()
    print('\n✅ Database validation completed')

if __name__ == '__main__':
    main()
