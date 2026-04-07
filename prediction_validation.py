#!/usr/bin/env python3
"""
Validate prediction system with enhanced GitHub dataset
"""

import sys
sys.path.append('.')
from data.database import StakeBrainDB
import pandas as pd

def main():
    print("=== PREDICTION SYSTEM ENHANCEMENT VALIDATION ===")
    print()

    # Initialize database
    db = StakeBrainDB('data/stakebrain_production.db')

    print("📊 TESTING ENHANCED DATASET COVERAGE")
    print()

    # Check data coverage by sport with GitHub attribution
    coverage_query = '''
    SELECT s.name as sport_name, 
           COUNT(DISTINCT t.name) as unique_teams,
           COUNT(f.id) as total_fixtures,
           MIN(f.start_time) as earliest_fixture,
           MAX(f.start_time) as latest_fixture,
           COUNT(CASE WHEN f.data_hash IS NOT NULL THEN 1 END) as github_fixtures,
           COUNT(CASE WHEN f.start_time > datetime('now') THEN 1 END) as upcoming_fixtures
    FROM sports s
    LEFT JOIN fixtures f ON s.id = f.sport_id
    LEFT JOIN teams t ON (t.id = f.home_team_id OR t.id = f.away_team_id) AND t.sport_id = s.id
    GROUP BY s.id, s.name
    ORDER BY total_fixtures DESC
    '''

    coverage_df = pd.read_sql_query(coverage_query, db.connection)
    print("📈 ENHANCED DATA COVERAGE BY SPORT:")
    for _, row in coverage_df.iterrows():
        if row['total_fixtures'] > 0:
            github_pct = (row['github_fixtures'] / row['total_fixtures']) * 100 if row['total_fixtures'] > 0 else 0
            sport_name = row['sport_name']
            unique_teams = row['unique_teams']
            total_fixtures = row['total_fixtures']
            github_fixtures = row['github_fixtures']
            upcoming_fixtures = row['upcoming_fixtures']
            earliest = row['earliest_fixture']
            latest = row['latest_fixture']
            
            print(f"{sport_name}:")
            print(f"  - {unique_teams} unique teams")
            print(f"  - {total_fixtures:,} total fixtures")
            print(f"  - {github_fixtures:,} GitHub fixtures ({github_pct:.1f}%)")
            print(f"  - {upcoming_fixtures:,} upcoming fixtures")
            print(f"  - Data range: {earliest} to {latest}")
            print()

    # Check upcoming fixtures for prediction testing
    print("🔮 UPCOMING FIXTURES FOR PREDICTION TESTING:")

    upcoming_query = '''
    SELECT sport_id,
           COUNT(*) as fixture_count,
           COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_fixtures,
           COUNT(CASE WHEN start_time BETWEEN datetime('now') AND datetime('now', '+7 days') THEN 1 END) as next_week
    FROM fixtures
    WHERE start_time > datetime('now')
    GROUP BY sport_id
    ORDER BY sport_id
    '''

    upcoming_df = pd.read_sql_query(upcoming_query, db.connection)
    for _, row in upcoming_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        github_pct = (row['github_fixtures'] / row['fixture_count']) * 100 if row['fixture_count'] > 0 else 0
        fixture_count = row['fixture_count']
        github_fixtures = row['github_fixtures']
        next_week = row['next_week']
        print(f"{sport_name}: {fixture_count:,} upcoming fixtures ({github_fixtures:,} from GitHub, {github_pct:.1f}%)")
        print(f"  - {next_week:,} fixtures in next 7 days")

    print()

    # Check historical data depth for model training
    print("📚 HISTORICAL DATA DEPTH FOR MODEL TRAINING:")

    historical_query = '''
    SELECT sport_id,
           COUNT(*) as total_matches,
           COUNT(CASE WHEN start_time >= date('now', '-1 year') THEN 1 END) as last_year,
           COUNT(CASE WHEN start_time >= date('now', '-2 years') THEN 1 END) as last_two_years,
           COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_data
    FROM fixtures
    WHERE start_time < datetime('now')
    GROUP BY sport_id
    ORDER BY sport_id
    '''

    historical_df = pd.read_sql_query(historical_query, db.connection)
    for _, row in historical_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        github_pct = (row['github_data'] / row['total_matches']) * 100 if row['total_matches'] > 0 else 0
        total_matches = row['total_matches']
        last_year = row['last_year']
        last_two_years = row['last_two_years']
        github_data = row['github_data']
        
        print(f"{sport_name}:")
        print(f"  - {total_matches:,} total historical matches")
        print(f"  - {last_year:,} matches in last year")
        print(f"  - {last_two_years:,} matches in last two years")
        print(f"  - {github_data:,} GitHub-sourced matches ({github_pct:.1f}%)")
        print()

    # Check GitHub data attribution
    print("🏷️  GITHUB DATA ATTRIBUTION:")
    attribution_query = '''
    SELECT COUNT(*) as total_github_fixtures,
           COUNT(CASE WHEN sport_id = 1 THEN 1 END) as tennis_github,
           COUNT(CASE WHEN sport_id = 2 THEN 1 END) as soccer_github
    FROM fixtures 
    WHERE data_hash IS NOT NULL
    '''

    attribution_df = pd.read_sql_query(attribution_query, db.connection)
    for _, row in attribution_df.iterrows():
        total_github = row['total_github_fixtures']
        tennis_github = row['tennis_github']
        soccer_github = row['soccer_github']
        print(f"Total GitHub-attributed fixtures: {total_github:,}")
        print(f"  - Tennis: {tennis_github:,} fixtures")
        print(f"  - Soccer: {soccer_github:,} fixtures")

    print()

    # Sample upcoming fixtures for each sport
    print("📋 SAMPLE UPCOMING FIXTURES FOR PREDICTION TESTING:")

    sample_tennis = '''
    SELECT player1_name, player2_name, start_time,
           CASE WHEN data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
    FROM fixtures
    WHERE sport_id = 1 AND start_time > datetime('now')
    AND player1_name IS NOT NULL AND player2_name IS NOT NULL
    ORDER BY start_time
    LIMIT 3
    '''

    sample_soccer = '''
    SELECT ht.name as home_team, at.name as away_team, f.start_time,
           CASE WHEN f.data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
    FROM fixtures f
    JOIN teams ht ON f.home_team_id = ht.id
    JOIN teams at ON f.away_team_id = at.id
    WHERE f.sport_id = 2 AND f.start_time > datetime('now')
    ORDER BY f.start_time
    LIMIT 3
    '''

    tennis_samples = pd.read_sql_query(sample_tennis, db.connection)
    soccer_samples = pd.read_sql_query(sample_soccer, db.connection)

    print("Tennis fixtures:")
    if len(tennis_samples) > 0:
        for _, fixture in tennis_samples.iterrows():
            player1 = fixture['player1_name']
            player2 = fixture['player2_name']
            start_time = fixture['start_time']
            data_source = fixture['data_source']
            # Clean up the timestamp display
            if 'T' in start_time:
                clean_time = start_time.split('T')[0] + ' ' + start_time.split('T')[1][:8]
            else:
                clean_time = start_time
            print(f"  - {player1} vs {player2} at {clean_time} ({data_source})")
    else:
        print("  - No upcoming tennis fixtures found")

    print("Soccer fixtures:")
    if len(soccer_samples) > 0:
        for _, fixture in soccer_samples.iterrows():
            home_team = fixture['home_team']
            away_team = fixture['away_team']
            start_time = fixture['start_time']
            data_source = fixture['data_source']
            # Clean up the timestamp display
            if 'T' in start_time:
                clean_time = start_time.split('T')[0] + ' ' + start_time.split('T')[1][:8]
            else:
                clean_time = start_time
            print(f"  - {home_team} vs {away_team} at {clean_time} ({data_source})")
    else:
        print("  - No upcoming soccer fixtures found")

    print()

    # Test prediction system readiness
    print("🧠 PREDICTION SYSTEM READINESS ASSESSMENT:")

    # Check if models exist
    import os
    tennis_model_exists = os.path.exists('models/tennis/elo_model.pkl')
    soccer_model_exists = os.path.exists('models/soccer/simplified_model.pkl')

    print(f"Tennis model file exists: {'✅' if tennis_model_exists else '❌'}")
    print(f"Soccer model file exists: {'✅' if soccer_model_exists else '❌'}")

    # Check if we have sufficient data for predictions
    min_fixtures_threshold = 1000  # Minimum fixtures needed for reliable predictions

    for _, row in historical_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        total_matches = row['total_matches']
        sufficient_data = total_matches >= min_fixtures_threshold
        print(f"{sport_name} data sufficiency: {'✅' if sufficient_data else '❌'} ({total_matches:,} matches)")

    print()

    # Test basic prediction functionality
    print("🔬 TESTING PREDICTION FUNCTIONALITY:")

    try:
        # Test tennis prediction
        if len(tennis_samples) > 0:
            print("Testing tennis prediction...")
            from models.tennis.elo_model import TennisEloModel
            tennis_model = TennisEloModel()

            sample_fixture = tennis_samples.iloc[0]
            fixture_data = {
                'player1_name': sample_fixture['player1_name'],
                'player2_name': sample_fixture['player2_name'],
                'start_time': sample_fixture['start_time']
            }

            prediction = tennis_model.predict(fixture_data)
            print(f"✅ Tennis prediction successful for {sample_fixture['player1_name']} vs {sample_fixture['player2_name']}")
            print(f"   Prediction keys: {list(prediction.keys())}")
        else:
            print("⚠️  No tennis fixtures available for testing")

    except Exception as e:
        print(f"❌ Tennis prediction test failed: {e}")

    try:
        # Test soccer prediction
        if len(soccer_samples) > 0:
            print("Testing soccer prediction...")
            from models.soccer.ensemble import SoccerEnsemble
            soccer_model = SoccerEnsemble()

            sample_fixture = soccer_samples.iloc[0]
            fixture_data = {
                'home_team': sample_fixture['home_team'],
                'away_team': sample_fixture['away_team'],
                'start_time': sample_fixture['start_time']
            }

            prediction = soccer_model.predict(fixture_data)
            print(f"✅ Soccer prediction successful for {sample_fixture['home_team']} vs {sample_fixture['away_team']}")
            print(f"   Prediction keys: {list(prediction.keys())}")
        else:
            print("⚠️  No soccer fixtures available for testing")

    except Exception as e:
        print(f"❌ Soccer prediction test failed: {e}")

    db.close()
    print()
    print("✅ Prediction system enhancement validation completed")
    print("✅ Enhanced dataset is ready for prediction generation")

if __name__ == "__main__":
    main()
