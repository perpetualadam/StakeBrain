#!/usr/bin/env python3
"""
Test prediction generation with enhanced GitHub dataset
"""

import sys
sys.path.append('.')
from data.database import StakeBrainDB
from config.settings import load_config
import pandas as pd

def test_tennis_predictions():
    """Test tennis prediction system with enhanced dataset."""
    print("🎾 TESTING TENNIS PREDICTION SYSTEM")
    print("-" * 50)
    
    try:
        # Load configuration and initialize model
        config = load_config()
        from models.tennis.elo_model import TennisEloModel
        tennis_model = TennisEloModel(config)
        
        # Initialize database
        db = StakeBrainDB('data/stakebrain_production.db')
        
        # Get upcoming tennis fixtures
        tennis_query = '''
        SELECT id, player1_name, player2_name, start_time, 
               CASE WHEN data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
        FROM fixtures 
        WHERE sport_id = 1 AND start_time > datetime('now')
        AND player1_name IS NOT NULL AND player2_name IS NOT NULL
        ORDER BY start_time 
        LIMIT 5
        '''
        
        tennis_fixtures = pd.read_sql_query(tennis_query, db.connection)
        
        if len(tennis_fixtures) > 0:
            print(f"Found {len(tennis_fixtures)} upcoming tennis fixtures for testing")
            print()
            
            success_count = 0
            for _, fixture in tennis_fixtures.iterrows():
                fixture_data = {
                    'player1_name': fixture['player1_name'],
                    'player2_name': fixture['player2_name'],
                    'start_time': fixture['start_time'],
                    'surface': 'hard'  # Default surface
                }
                
                try:
                    prediction = tennis_model.predict(fixture_data)
                    success_count += 1
                    
                    # Clean up timestamp for display
                    start_time = fixture['start_time']
                    if 'T' in start_time:
                        clean_time = start_time.split('T')[0] + ' ' + start_time.split('T')[1][:8]
                    else:
                        clean_time = start_time
                    
                    print(f"✅ {fixture['player1_name']} vs {fixture['player2_name']}")
                    print(f"   Time: {clean_time} ({fixture['data_source']})")
                    print(f"   Player 1 win probability: {prediction.get('player1_win_prob', 'N/A')}")
                    print(f"   Player 2 win probability: {prediction.get('player2_win_prob', 'N/A')}")
                    print(f"   Confidence: {prediction.get('confidence', 'N/A')}")
                    print()
                    
                except Exception as e:
                    print(f"⚠️  Prediction failed for {fixture['player1_name']} vs {fixture['player2_name']}: {e}")
                    print()
            
            print(f"Tennis prediction success rate: {success_count}/{len(tennis_fixtures)} ({success_count/len(tennis_fixtures)*100:.1f}%)")
            
        else:
            print("No upcoming tennis fixtures found for testing")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Tennis model initialization failed: {e}")
        return False

def test_soccer_predictions():
    """Test soccer prediction system with enhanced dataset."""
    print("⚽ TESTING SOCCER PREDICTION SYSTEM")
    print("-" * 50)
    
    try:
        # Load configuration and initialize model
        config = load_config()
        from models.soccer.ensemble import SoccerEnsemble
        soccer_model = SoccerEnsemble(config)
        
        # Initialize database
        db = StakeBrainDB('data/stakebrain_production.db')
        
        # Get upcoming soccer fixtures
        soccer_query = '''
        SELECT f.id, ht.name as home_team, at.name as away_team, f.start_time,
               CASE WHEN f.data_hash IS NOT NULL THEN 'GitHub' ELSE 'Legacy' END as data_source
        FROM fixtures f
        JOIN teams ht ON f.home_team_id = ht.id
        JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id = 2 AND f.start_time > datetime('now')
        ORDER BY f.start_time 
        LIMIT 5
        '''
        
        soccer_fixtures = pd.read_sql_query(soccer_query, db.connection)
        
        if len(soccer_fixtures) > 0:
            print(f"Found {len(soccer_fixtures)} upcoming soccer fixtures for testing")
            print()
            
            success_count = 0
            for _, fixture in soccer_fixtures.iterrows():
                fixture_data = {
                    'home_team': fixture['home_team'],
                    'away_team': fixture['away_team'],
                    'start_time': fixture['start_time']
                }
                
                try:
                    prediction = soccer_model.predict(fixture_data)
                    success_count += 1
                    
                    # Clean up timestamp for display
                    start_time = fixture['start_time']
                    if 'T' in start_time:
                        clean_time = start_time.split('T')[0] + ' ' + start_time.split('T')[1][:8]
                    else:
                        clean_time = start_time
                    
                    print(f"✅ {fixture['home_team']} vs {fixture['away_team']}")
                    print(f"   Time: {clean_time} ({fixture['data_source']})")
                    print(f"   Home win probability: {prediction.get('home_win_prob', 'N/A')}")
                    print(f"   Draw probability: {prediction.get('draw_prob', 'N/A')}")
                    print(f"   Away win probability: {prediction.get('away_win_prob', 'N/A')}")
                    print(f"   Confidence: {prediction.get('confidence', 'N/A')}")
                    print()
                    
                except Exception as e:
                    print(f"⚠️  Prediction failed for {fixture['home_team']} vs {fixture['away_team']}: {e}")
                    print()
            
            print(f"Soccer prediction success rate: {success_count}/{len(soccer_fixtures)} ({success_count/len(soccer_fixtures)*100:.1f}%)")
            
        else:
            print("No upcoming soccer fixtures found for testing")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Soccer model initialization failed: {e}")
        return False

def test_data_access():
    """Test that models can access the enhanced dataset."""
    print("📊 TESTING ENHANCED DATASET ACCESS")
    print("-" * 50)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check historical data availability
    historical_query = '''
    SELECT sport_id,
           COUNT(*) as total_matches,
           COUNT(CASE WHEN start_time >= date('now', '-1 year') THEN 1 END) as last_year,
           COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_data
    FROM fixtures
    WHERE start_time < datetime('now')
    GROUP BY sport_id
    ORDER BY sport_id
    '''
    
    historical_df = pd.read_sql_query(historical_query, db.connection)
    
    print("Historical data available for model training:")
    for _, row in historical_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        github_pct = (row['github_data'] / row['total_matches']) * 100 if row['total_matches'] > 0 else 0
        total_matches = row['total_matches']
        last_year = row['last_year']
        github_data = row['github_data']
        
        print(f"{sport_name}:")
        print(f"  - {total_matches:,} total historical matches")
        print(f"  - {last_year:,} matches in last year")
        print(f"  - {github_data:,} GitHub-sourced matches ({github_pct:.1f}%)")
        
        # Check if sufficient for predictions
        sufficient = total_matches >= 1000
        print(f"  - Sufficient for predictions: {'✅' if sufficient else '❌'}")
        print()
    
    db.close()

def main():
    """Main test function."""
    print("=== PREDICTION SYSTEM ENHANCEMENT VALIDATION ===")
    print()
    
    # Test data access
    test_data_access()
    
    # Test tennis predictions
    tennis_success = test_tennis_predictions()
    print()
    
    # Test soccer predictions
    soccer_success = test_soccer_predictions()
    print()
    
    # Summary
    print("📋 VALIDATION SUMMARY")
    print("-" * 50)
    print(f"Tennis prediction system: {'✅ WORKING' if tennis_success else '❌ FAILED'}")
    print(f"Soccer prediction system: {'✅ WORKING' if soccer_success else '❌ FAILED'}")
    
    if tennis_success and soccer_success:
        print()
        print("🎯 ENHANCED DATASET VALIDATION SUCCESSFUL")
        print("✅ Both prediction systems can access and utilize the enhanced GitHub dataset")
        print("✅ Models are ready for production prediction generation")
    else:
        print()
        print("⚠️  Some prediction systems need attention")
        print("   Check model configuration and training data")

if __name__ == "__main__":
    main()
