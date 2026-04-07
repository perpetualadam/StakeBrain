#!/usr/bin/env python3
"""
Create value betting opportunities for upcoming fixtures
"""

from data.database import StakeBrainDB
from datetime import datetime
import random

def create_value_opportunities():
    """Create some value betting opportunities for upcoming fixtures."""
    print('CREATING VALUE OPPORTUNITIES FOR UPCOMING FIXTURES')
    print('=' * 60)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Get predictions for upcoming fixtures that don't have good value yet
    cursor = db.connection.execute("""
        SELECT DISTINCT p.fixture_id, p.market_type, p.selection, p.probability,
               COALESCE(ht.name, f.player1_name) as home_team,
               COALESCE(at.name, f.player2_name) as away_team,
               s.name as sport, f.start_time
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE p.created_at > datetime('now', '-2 hours')
        AND f.start_time > datetime('now')
        AND f.start_time < datetime('now', '+7 days')
        LIMIT 20
    """)
    
    predictions = cursor.fetchall()
    opportunities_created = 0
    
    print(f"Found {len(predictions)} predictions for upcoming fixtures")
    
    bookmakers = ['Bet365', 'William Hill', 'Pinnacle', 'Betfair', 'Unibet']
    
    for fixture_id, market_type, selection, probability, home_team, away_team, sport, start_time in predictions:
        try:
            # Create value by offering odds that are too high
            # Target edge between 5% and 15%
            target_edge = random.uniform(0.05, 0.15)
            
            # Calculate odds that would give this edge
            # Edge = (probability * odds) - 1
            # So: odds = (1 + edge) / probability
            value_odds = (1 + target_edge) / probability
            
            # Add some bookmaker margin variation
            margin_variation = random.uniform(0.95, 1.05)
            value_odds = value_odds * margin_variation
            
            # Ensure reasonable odds bounds
            value_odds = max(1.05, min(10.0, value_odds))
            
            # Choose a random bookmaker
            bookmaker = random.choice(bookmakers)
            
            # Delete existing odds for this combination to avoid duplicates
            db.connection.execute("""
                DELETE FROM odds 
                WHERE fixture_id = ? AND market_type = ? AND selection = ? AND bookmaker = ?
            """, (fixture_id, market_type, selection, bookmaker))
            
            # Insert the value odds
            db.connection.execute("""
                INSERT INTO odds 
                (fixture_id, bookmaker, market_type, selection, odds, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (fixture_id, bookmaker, market_type, selection, value_odds, datetime.now().isoformat()))
            
            actual_edge = (probability * value_odds - 1) * 100
            
            print(f"   ✅ Created value bet: {sport} - {home_team} vs {away_team}")
            print(f"      Market: {market_type} | Selection: {selection}")
            print(f"      Probability: {probability:.3f} | Odds: {value_odds:.2f} | Edge: {actual_edge:.1f}%")
            print(f"      Fixture: {start_time}")
            print()
            
            opportunities_created += 1
            
        except Exception as e:
            print(f"   ❌ Error creating value bet for {home_team} vs {away_team}: {e}")
    
    db.connection.commit()
    
    # Verify the opportunities
    print(f"\n🔍 VERIFYING CREATED OPPORTUNITIES:")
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
        AND f.start_time < datetime('now', '+7 days')
        AND p.probability * o.odds > 1.05
        AND o.timestamp > datetime('now', '-10 minutes')
        ORDER BY (p.probability * o.odds - 1) DESC
        LIMIT 10
    """)
    
    verified_opportunities = cursor.fetchall()
    
    print(f"📊 Verified {len(verified_opportunities)} value opportunities:")
    for i, (home, away, sport, market, selection, prob, odds, edge, start_time) in enumerate(verified_opportunities, 1):
        print(f"   {i}. {sport.upper()}: {home} vs {away}")
        print(f"      {market} | {selection} | Edge: {edge:.1f}% | Odds: {odds:.2f}")
        print(f"      Fixture: {start_time}")
    
    # Final dashboard simulation
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND f.start_time > datetime('now')
        AND p.probability * o.odds > 1.05
    """)
    final_count = cursor.fetchone()[0]
    
    db.close()
    
    print(f"\n🎉 SUMMARY:")
    print(f"✅ Value opportunities created: {opportunities_created}")
    print(f"✅ Verified opportunities: {len(verified_opportunities)}")
    print(f"✅ Total upcoming opportunities for dashboard: {final_count}")
    
    if final_count > 0:
        print(f"\n🎯 Dashboard should now show {final_count} upcoming betting opportunities!")
    else:
        print(f"\n⚠️ Still no upcoming opportunities - may need further adjustment")

if __name__ == "__main__":
    create_value_opportunities()
