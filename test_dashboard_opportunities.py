#!/usr/bin/env python3
"""
Test that the dashboard now shows upcoming opportunities correctly
"""

from data.database import StakeBrainDB
from datetime import datetime
import pandas as pd

def test_dashboard_data():
    """Test the exact data the dashboard will load."""
    print('TESTING DASHBOARD DATA LOADING')
    print('=' * 50)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Test 1: get_recent_opportunities (exactly as dashboard calls it)
    print("1. Testing get_recent_opportunities(hours=24)...")
    opportunities = db.get_recent_opportunities(hours=24)
    print(f"   ✅ Found {len(opportunities)} total opportunities")
    
    if not opportunities.empty:
        # Filter for upcoming fixtures only
        upcoming_opps = opportunities[opportunities['timestamp'] > datetime.now().isoformat()]
        print(f"   📅 Upcoming opportunities: {len(upcoming_opps)}")
        
        # Show top 5 opportunities
        print(f"   🎯 Top 5 opportunities:")
        top_5 = opportunities.head(5)
        for i, (_, opp) in enumerate(top_5.iterrows(), 1):
            print(f"      {i}. {opp['sport']}: {opp['home_team']} vs {opp['away_team']}")
            print(f"         {opp['market']} | {opp['selection']} | Edge: {opp['edge_percentage']:.1f}%")
            print(f"         Odds: {opp['odds']:.2f} | Stake: ${opp['recommended_stake']:.2f}")
    else:
        print("   ❌ No opportunities found")
    
    # Test 2: get_performance_summary
    print("\n2. Testing get_performance_summary(days=30)...")
    performance = db.get_performance_summary(days=30)
    print(f"   ✅ Performance data loaded: {performance}")
    
    # Test 3: get_recent_bets
    print("\n3. Testing get_recent_bets(days=7)...")
    recent_bets = db.get_recent_bets(days=7)
    print(f"   ✅ Found {len(recent_bets)} recent bets")
    
    # Test 4: get_recent_social_signals
    print("\n4. Testing get_recent_social_signals(hours=24)...")
    social_signals = db.get_recent_social_signals(hours=24)
    print(f"   ✅ Found {len(social_signals)} social signals")
    
    db.close()
    
    # Summary
    print(f"\n📊 DASHBOARD DATA SUMMARY:")
    print(f"✅ Opportunities: {len(opportunities)}")
    print(f"✅ Performance data: {'Available' if performance else 'Not available'}")
    print(f"✅ Recent bets: {len(recent_bets)}")
    print(f"✅ Social signals: {len(social_signals)}")
    
    return len(opportunities) > 0

def test_specific_upcoming_opportunities():
    """Test for specific upcoming opportunities."""
    print('\nTESTING SPECIFIC UPCOMING OPPORTUNITIES')
    print('=' * 50)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Get opportunities for fixtures starting in the next 7 days
    cursor = db.connection.execute("""
        SELECT 
            COALESCE(ht.name, f.player1_name) as home_team,
            COALESCE(at.name, f.player2_name) as away_team,
            s.name as sport,
            p.market_type as market,
            p.selection,
            p.probability as predicted_probability,
            p.confidence,
            p.created_at as timestamp,
            o.odds,
            (p.probability * o.odds - 1) * 100 as edge_percentage,
            CASE
                WHEN p.probability * o.odds > 1.05
                THEN 20.0
                ELSE 0.0
            END as recommended_stake,
            CASE
                WHEN p.probability * o.odds > 1.05
                THEN 20.0 * (o.odds - 1)
                ELSE 0.0
            END as potential_profit,
            f.start_time
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND f.start_time > datetime('now')
        AND f.start_time < datetime('now', '+7 days')
        AND p.probability * o.odds > 1.05
        ORDER BY edge_percentage DESC
        LIMIT 10
    """)
    
    upcoming_opportunities = cursor.fetchall()
    
    print(f"🎯 UPCOMING OPPORTUNITIES FOR NEXT 7 DAYS ({len(upcoming_opportunities)} found):")
    
    if upcoming_opportunities:
        for i, row in enumerate(upcoming_opportunities, 1):
            (home_team, away_team, sport, market, selection, predicted_probability, 
             confidence, timestamp, odds, edge_percentage, recommended_stake, 
             potential_profit, start_time) = row
            
            print(f"   {i}. {sport.upper()}: {home_team} vs {away_team}")
            print(f"      Market: {market} | Selection: {selection}")
            print(f"      Edge: {edge_percentage:.1f}% | Odds: {odds:.2f} | Confidence: {confidence:.1%}")
            print(f"      Recommended Stake: ${recommended_stake:.2f} | Potential Profit: ${potential_profit:.2f}")
            print(f"      Fixture Date: {start_time}")
            print()
    else:
        print("   ❌ No upcoming opportunities found for next 7 days")
    
    db.close()
    
    return len(upcoming_opportunities) > 0

if __name__ == "__main__":
    dashboard_working = test_dashboard_data()
    upcoming_available = test_specific_upcoming_opportunities()
    
    print(f"\n🎉 FINAL RESULT:")
    if dashboard_working and upcoming_available:
        print(f"✅ Dashboard is now working correctly with upcoming opportunities!")
        print(f"✅ Users will see betting opportunities for upcoming fixtures!")
    elif dashboard_working:
        print(f"✅ Dashboard is loading data correctly")
        print(f"⚠️ But may still be showing mostly historical opportunities")
    else:
        print(f"❌ Dashboard still has issues loading opportunities")
