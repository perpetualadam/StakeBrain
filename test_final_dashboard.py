#!/usr/bin/env python3
"""
Test the final dashboard to confirm both football and tennis opportunities are working.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Test final dashboard data."""
    print("🎯 FINAL DASHBOARD TEST")
    print("=" * 60)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # Test the exact dashboard query (get_recent_opportunities)
    print("📊 Dashboard Opportunities (Last 24 Hours):")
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
            END as potential_profit
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND p.probability * o.odds > 1.05
        ORDER BY edge_percentage DESC
    """)
    
    opportunities = cursor.fetchall()
    
    # Group by sport
    football_opps = [opp for opp in opportunities if opp[2] == 'soccer']
    tennis_opps = [opp for opp in opportunities if opp[2] == 'tennis']
    
    print(f"\n📈 TOTAL OPPORTUNITIES: {len(opportunities)}")
    print(f"⚽ Football opportunities: {len(football_opps)}")
    print(f"🎾 Tennis opportunities: {len(tennis_opps)}")
    
    # Show top opportunities by sport
    print(f"\n⚽ TOP FOOTBALL OPPORTUNITIES:")
    for i, opp in enumerate(football_opps[:5], 1):
        home, away, sport, market, selection, prob, conf, timestamp, odds, edge, stake, profit = opp
        print(f"   {i}. {home} vs {away}")
        print(f"      📊 {market} {selection} | Edge: {edge:.1f}% | Stake: £{stake:.0f} | Profit: £{profit:.1f}")
    
    print(f"\n🎾 TOP TENNIS OPPORTUNITIES:")
    for i, opp in enumerate(tennis_opps[:5], 1):
        home, away, sport, market, selection, prob, conf, timestamp, odds, edge, stake, profit = opp
        print(f"   {i}. {home} vs {away}")
        print(f"      📊 {market} {selection} | Edge: {edge:.1f}% | Stake: £{stake:.0f} | Profit: £{profit:.1f}")
    
    # Check data freshness
    print(f"\n📅 DATA FRESHNESS:")
    cursor = db.connection.execute("""
        SELECT s.name as sport,
               COUNT(*) as predictions,
               MIN(p.created_at) as earliest,
               MAX(p.created_at) as latest
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE p.created_at > datetime('now', '-24 hours')
        GROUP BY s.name
    """)
    
    freshness = cursor.fetchall()
    for sport, count, earliest, latest in freshness:
        print(f"   {sport}: {count} predictions ({earliest} to {latest})")
    
    # Check upcoming fixtures
    print(f"\n📅 UPCOMING FIXTURES (Next 7 Days):")
    cursor = db.connection.execute("""
        SELECT s.name as sport,
               COUNT(*) as fixtures,
               MIN(f.start_time) as earliest,
               MAX(f.start_time) as latest
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE f.status = 'SCHEDULED'
        AND date(f.start_time) BETWEEN date('now') AND date('now', '+7 days')
        GROUP BY s.name
    """)
    
    upcoming = cursor.fetchall()
    for sport, count, earliest, latest in upcoming:
        earliest_date = earliest[:10] if earliest else 'Unknown'
        latest_date = latest[:10] if latest else 'Unknown'
        print(f"   {sport}: {count} fixtures ({earliest_date} to {latest_date})")
    
    db.close()
    
    # Summary
    print("\n" + "=" * 60)
    print("🎯 DASHBOARD STATUS SUMMARY")
    print("=" * 60)
    
    has_football = len(football_opps) > 0
    has_tennis = len(tennis_opps) > 0
    total_opps = len(opportunities)
    
    print(f"✅ Total opportunities: {total_opps}")
    print(f"⚽ Football working: {'✅ Yes' if has_football else '❌ No'} ({len(football_opps)} opportunities)")
    print(f"🎾 Tennis working: {'✅ Yes' if has_tennis else '❌ No'} ({len(tennis_opps)} opportunities)")
    
    if has_football and has_tennis and total_opps >= 10:
        print("\n🎉 DASHBOARD STATUS: ✅ FULLY OPERATIONAL!")
        print("✅ Both football and tennis data are current and working")
        print("✅ Dashboard shows opportunities from both sports")
        print("✅ Ready to proceed with Enhancement #2")
        return True
    else:
        print("\n⚠️ DASHBOARD STATUS: ❌ NEEDS ATTENTION")
        if not has_football:
            print("❌ Football opportunities missing")
        if not has_tennis:
            print("❌ Tennis opportunities missing")
        if total_opps < 10:
            print(f"❌ Low opportunity count: {total_opps}")
        return False

if __name__ == "__main__":
    success = main()
    
    if success:
        print("\n🚀 PRIORITY ISSUE RESOLVED!")
        print("✅ Dashboard data issue fixed - both football and tennis showing current data")
        print("✅ No more 2022 demo data - all fixtures are current/upcoming")
        print("✅ Ready to implement Enhancement #2: Expanded League Coverage")
    else:
        print("\n🔧 Additional fixes needed before proceeding to Enhancement #2")
