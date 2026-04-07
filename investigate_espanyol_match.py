#!/usr/bin/env python3
"""
Investigate the Oviedo vs Espanyol match prediction accuracy
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from data.database import StakeBrainDB
import pandas as pd
from datetime import datetime

def investigate_espanyol_match():
    """Investigate the Oviedo vs Espanyol match from October 17, 2025."""
    print("OVIEDO VS ESPANYOL MATCH INVESTIGATION")
    print("=" * 45)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # 1. Search for the specific fixture
    print("1. SEARCHING FOR OVIEDO VS ESPANYOL FIXTURE")
    print("-" * 45)
    
    # Search for fixtures with these team names
    fixture_search_query = """
        SELECT f.id, f.player1_name, f.player2_name, f.home_team_id, f.away_team_id,
               f.start_time, f.status, f.sport_id, s.name as sport,
               ht.name as home_team_name, at.name as away_team_name
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE (f.player1_name LIKE '%Oviedo%' OR f.player2_name LIKE '%Oviedo%'
               OR ht.name LIKE '%Oviedo%' OR at.name LIKE '%Oviedo%')
           OR (f.player1_name LIKE '%Espanyol%' OR f.player2_name LIKE '%Espanyol%'
               OR ht.name LIKE '%Espanyol%' OR at.name LIKE '%Espanyol%')
        ORDER BY f.start_time DESC
    """
    
    fixtures = pd.read_sql_query(fixture_search_query, db.connection)
    
    if not fixtures.empty:
        print(f"Found {len(fixtures)} fixtures involving Oviedo or Espanyol:")
        for idx, row in fixtures.iterrows():
            home = row['home_team_name'] if row['home_team_name'] else row['player1_name']
            away = row['away_team_name'] if row['away_team_name'] else row['player2_name']
            print(f"  ID {row['id']}: {home} vs {away}")
            print(f"    Date: {row['start_time']}")
            print(f"    Sport: {row['sport']}")
            print(f"    Status: {row['status']}")
            print()
    else:
        print("❌ NO FIXTURES FOUND involving Oviedo or Espanyol")
    
    # 2. Check if teams exist in teams table
    print("2. CHECKING TEAMS TABLE")
    print("-" * 25)
    
    teams_query = """
        SELECT t.id, t.name, t.sport_id, s.name as sport_name
        FROM teams t
        JOIN sports s ON t.sport_id = s.id
        WHERE t.name LIKE '%Oviedo%' OR t.name LIKE '%Espanyol%'
        ORDER BY t.name
    """
    
    teams = pd.read_sql_query(teams_query, db.connection)
    
    if not teams.empty:
        print(f"Found {len(teams)} teams with Oviedo or Espanyol:")
        for idx, row in teams.iterrows():
            print(f"  ID {row['id']}: {row['name']} ({row['sport_name']})")
    else:
        print("❌ NO TEAMS FOUND with Oviedo or Espanyol in name")
    
    # 3. Search for any predictions involving these teams
    print("\n3. CHECKING PREDICTIONS")
    print("-" * 23)
    
    if not fixtures.empty:
        fixture_ids = fixtures['id'].tolist()
        fixture_ids_str = ','.join(map(str, fixture_ids))
        
        predictions_query = f"""
            SELECT p.id, p.fixture_id, p.market_type, p.selection, 
                   p.probability, p.confidence, p.created_at,
                   f.player1_name, f.player2_name, f.start_time
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            WHERE p.fixture_id IN ({fixture_ids_str})
            ORDER BY p.created_at DESC
        """
        
        predictions = pd.read_sql_query(predictions_query, db.connection)
        
        if not predictions.empty:
            print(f"Found {len(predictions)} predictions for these fixtures:")
            for idx, row in predictions.iterrows():
                print(f"  Fixture: {row['player1_name']} vs {row['player2_name']}")
                print(f"  Market: {row['market_type']}")
                print(f"  Selection: {row['selection']}")
                print(f"  Probability: {row['probability']:.3f}")
                print(f"  Confidence: {row['confidence']:.3f}")
                print(f"  Created: {row['created_at']}")
                print()
        else:
            print("❌ NO PREDICTIONS FOUND for these fixtures")
    else:
        print("❌ Cannot check predictions - no fixtures found")
    
    # 4. Check for similar team names (fuzzy matching)
    print("4. FUZZY SEARCH FOR SIMILAR TEAM NAMES")
    print("-" * 40)
    
    similar_teams_query = """
        SELECT DISTINCT name, sport_id
        FROM teams
        WHERE name LIKE '%Real%' OR name LIKE '%Oviedo%' 
           OR name LIKE '%Espanyol%' OR name LIKE '%Espanol%'
           OR name LIKE '%Barcelona%' OR name LIKE '%Madrid%'
        ORDER BY name
    """
    
    similar_teams = pd.read_sql_query(similar_teams_query, db.connection)
    
    if not similar_teams.empty:
        print(f"Found {len(similar_teams)} teams with similar names:")
        for idx, row in similar_teams.iterrows():
            print(f"  {row['name']} (sport_id: {row['sport_id']})")
    else:
        print("No similar team names found")
    
    # 5. Check recent soccer fixtures around October 17, 2025
    print("\n5. RECENT SOCCER FIXTURES AROUND OCT 17, 2025")
    print("-" * 47)
    
    recent_fixtures_query = """
        SELECT f.id, f.player1_name, f.player2_name, f.start_time, f.status,
               ht.name as home_team_name, at.name as away_team_name
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE s.name = 'soccer'
        AND f.start_time BETWEEN '2025-10-16' AND '2025-10-18'
        ORDER BY f.start_time
    """
    
    recent_fixtures = pd.read_sql_query(recent_fixtures_query, db.connection)
    
    if not recent_fixtures.empty:
        print(f"Found {len(recent_fixtures)} soccer fixtures around Oct 17, 2025:")
        for idx, row in recent_fixtures.iterrows():
            home = row['home_team_name'] if row['home_team_name'] else row['player1_name']
            away = row['away_team_name'] if row['away_team_name'] else row['player2_name']
            print(f"  {home} vs {away} | {row['start_time']} | {row['status']}")
    else:
        print("❌ NO SOCCER FIXTURES found around Oct 17, 2025")
    
    # 6. Summary and analysis
    print("\n6. INVESTIGATION SUMMARY")
    print("-" * 27)
    
    fixture_found = not fixtures.empty
    teams_found = not teams.empty
    predictions_found = not fixtures.empty and not predictions.empty
    
    print(f"Fixture exists: {'✅ YES' if fixture_found else '❌ NO'}")
    print(f"Teams in database: {'✅ YES' if teams_found else '❌ NO'}")
    print(f"Predictions made: {'✅ YES' if predictions_found else '❌ NO'}")
    
    if not fixture_found:
        print("\n🔍 ANALYSIS: Missing fixture indicates potential coverage gap")
        print("   - Teams may not be in our database")
        print("   - League may not be covered by our data sources")
        print("   - Data collection may have failed for this match")
    
    if fixture_found and not predictions_found:
        print("\n🔍 ANALYSIS: Fixture exists but no predictions made")
        print("   - Prediction algorithm may have skipped this match")
        print("   - Insufficient data for prediction confidence")
        print("   - Technical issue during prediction generation")
    
    if predictions_found:
        print("\n🔍 ANALYSIS: Predictions were made - need to examine accuracy")
        print("   - Compare predicted outcome vs actual result (Espanyol won 2-0)")
        print("   - Review prediction confidence and probability")
        print("   - Assess if this was a reasonable prediction given available data")
    
    db.close()

if __name__ == "__main__":
    investigate_espanyol_match()
