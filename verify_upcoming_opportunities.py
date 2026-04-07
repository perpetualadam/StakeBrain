#!/usr/bin/env python3
"""
Verify that we have opportunities for upcoming fixtures
"""

from data.database import StakeBrainDB
from datetime import datetime

def verify_opportunities():
    """Verify opportunities for upcoming fixtures."""
    print('VERIFYING UPCOMING OPPORTUNITIES')
    print('=' * 50)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check opportunities for upcoming fixtures specifically
    cursor = db.connection.execute("""
        SELECT 
            COALESCE(ht.name, f.player1_name) as home_team,
            COALESCE(at.name, f.player2_name) as away_team,
            s.name as sport,
            p.market_type, p.selection, p.probability, o.odds,
            (p.probability * o.odds - 1) * 100 as edge_percentage,
            f.start_time
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-2 hours')
        AND f.start_time > datetime('now')
        AND p.probability * o.odds > 1.05
        ORDER BY f.start_time ASC, (p.probability * o.odds - 1) DESC
        LIMIT 10
    """)
    
    upcoming_opportunities = cursor.fetchall()
    
    print(f"🎯 UPCOMING OPPORTUNITIES ({len(upcoming_opportunities)} found):")
    
    if upcoming_opportunities:
        for i, (home, away, sport, market, selection, prob, odds, edge, start_time) in enumerate(upcoming_opportunities, 1):
            print(f"   {i}. {sport.upper()}: {home} vs {away}")
            print(f"      Market: {market} | Selection: {selection}")
            print(f"      Edge: {edge:.1f}% | Odds: {odds:.2f} | Prob: {prob:.3f}")
            print(f"      Fixture Date: {start_time}")
            print()
    else:
        print("   ❌ No upcoming opportunities found")
        
        # Debug: Check if we have predictions for upcoming fixtures
        cursor = db.connection.execute("""
            SELECT COUNT(*) FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            WHERE p.created_at > datetime('now', '-2 hours')
            AND f.start_time > datetime('now')
        """)
        upcoming_predictions = cursor.fetchone()[0]
        print(f"   📊 Predictions for upcoming fixtures: {upcoming_predictions}")
        
        # Debug: Check if we have odds for those predictions
        cursor = db.connection.execute("""
            SELECT COUNT(*) FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
            WHERE p.created_at > datetime('now', '-2 hours')
            AND f.start_time > datetime('now')
            AND o.timestamp > datetime('now', '-2 hours')
        """)
        upcoming_with_odds = cursor.fetchone()[0]
        print(f"   📊 Predictions with odds for upcoming fixtures: {upcoming_with_odds}")
    
    # Check what the dashboard query returns now
    print(f"\n📱 DASHBOARD QUERY SIMULATION:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND p.probability * o.odds > 1.05
    """)
    dashboard_count = cursor.fetchone()[0]
    print(f"   Total opportunities dashboard will show: {dashboard_count}")
    
    # Check specifically for upcoming fixtures in dashboard query
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND f.start_time > datetime('now')
        AND p.probability * o.odds > 1.05
    """)
    upcoming_dashboard_count = cursor.fetchone()[0]
    print(f"   Upcoming opportunities dashboard will show: {upcoming_dashboard_count}")
    
    db.close()
    
    return len(upcoming_opportunities) > 0

if __name__ == "__main__":
    verify_opportunities()
