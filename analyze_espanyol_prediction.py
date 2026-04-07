#!/usr/bin/env python3
"""
Analyze the specific Oviedo vs Espanyol prediction accuracy
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from data.database import StakeBrainDB
import pandas as pd

def analyze_espanyol_prediction():
    """Analyze the Oviedo vs Espanyol prediction accuracy."""
    print("DETAILED ANALYSIS: OVIEDO VS ESPANYOL PREDICTIONS")
    print("=" * 55)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Get the specific fixture (ID 11043 from investigation)
    fixture_query = """
        SELECT f.id, f.player1_name, f.player2_name, f.start_time, f.status,
               ht.name as home_team, at.name as away_team
        FROM fixtures f
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE f.id = 11043
    """
    
    fixture = pd.read_sql_query(fixture_query, db.connection)
    if not fixture.empty:
        row = fixture.iloc[0]
        print(f"FIXTURE: {row['home_team']} vs {row['away_team']}")
        print(f"Date: {row['start_time']}")
        print(f"Status: {row['status']}")
        print()
    
    # Get all predictions for this fixture
    pred_query = """
        SELECT market_type, selection, probability, confidence, created_at
        FROM predictions
        WHERE fixture_id = 11043
        ORDER BY probability DESC
    """
    
    predictions = pd.read_sql_query(pred_query, db.connection)
    if not predictions.empty:
        print("STAKEBRAIN PREDICTIONS:")
        for idx, row in predictions.iterrows():
            prob_pct = row['probability'] * 100
            print(f"  {row['selection']}: {prob_pct:.1f}% (confidence: {row['confidence']:.3f})")
        
        print()
        print("PREDICTION ANALYSIS:")
        
        home_prob = predictions[predictions['selection'] == 'home']['probability'].iloc[0]
        away_prob = predictions[predictions['selection'] == 'away']['probability'].iloc[0]
        draw_prob = predictions[predictions['selection'] == 'draw']['probability'].iloc[0]
        
        print(f"  Real Oviedo (home) win: {home_prob:.1%}")
        print(f"  RCD Espanyol (away) win: {away_prob:.1%}")
        print(f"  Draw: {draw_prob:.1%}")
        print()
        
        # Determine predicted winner
        if home_prob > away_prob and home_prob > draw_prob:
            predicted_winner = "Real Oviedo (home)"
            predicted_prob = home_prob
        elif away_prob > home_prob and away_prob > draw_prob:
            predicted_winner = "RCD Espanyol (away)"
            predicted_prob = away_prob
        else:
            predicted_winner = "Draw"
            predicted_prob = draw_prob
        
        print(f"STAKEBRAIN PREDICTED: {predicted_winner} ({predicted_prob:.1%})")
        print(f"ACTUAL RESULT: RCD Espanyol won 2-0")
        print()
        
        # Analyze accuracy
        if "Oviedo" in predicted_winner:
            print("❌ PREDICTION INCORRECT: StakeBrain predicted Oviedo would win")
            print("   Actual: Espanyol won 2-0")
            print(f"   Prediction confidence: {predictions['confidence'].iloc[0]:.3f}")
            print()
            print("POSSIBLE REASONS FOR INCORRECT PREDICTION:")
            print("   - Home advantage bias (Oviedo playing at home)")
            print("   - Insufficient recent form data")
            print("   - Missing key player information")
            print("   - League position/strength not properly weighted")
            print("   - Small sample size for prediction model")
        else:
            print("✅ PREDICTION CORRECT")
    
    # Check if there were any odds for this match
    odds_query = """
        SELECT market_type, selection, odds, bookmaker, created_at
        FROM odds
        WHERE fixture_id = 11043
        ORDER BY created_at DESC
    """
    
    odds = pd.read_sql_query(odds_query, db.connection)
    if not odds.empty:
        print("\nBOOKMAKER ODDS:")
        for idx, row in odds.iterrows():
            print(f"  {row['selection']}: {row['odds']} ({row['bookmaker']})")
    else:
        print("\n❌ NO BOOKMAKER ODDS FOUND for this fixture")
        print("   This may have contributed to prediction inaccuracy")
    
    db.close()

if __name__ == "__main__":
    analyze_espanyol_prediction()
