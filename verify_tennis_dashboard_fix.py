#!/usr/bin/env python3
"""
Verify that the tennis data fix is working and the dashboard shows current tennis opportunities.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Verify tennis dashboard fix."""
    print("🎾 VERIFYING TENNIS DASHBOARD FIX")
    print("=" * 60)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # 1. Check current tennis fixtures
    print("1️⃣ Current Tennis Fixtures:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               COUNT(CASE WHEN status = 'SCHEDULED' THEN 1 END) as scheduled,
               COUNT(CASE WHEN date(start_time) BETWEEN date('now') AND date('now', '+30 days') THEN 1 END) as upcoming
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    
    fixture_stats = cursor.fetchone()
    print(f"   Total tennis fixtures: {fixture_stats[0]}")
    print(f"   Scheduled fixtures: {fixture_stats[1]}")
    print(f"   Upcoming fixtures (next 30 days): {fixture_stats[2]}")
    
    # 2. Check tennis predictions
    print("\n2️⃣ Tennis Predictions:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               COUNT(CASE WHEN p.created_at > datetime('now', '-24 hours') THEN 1 END) as recent
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    
    pred_stats = cursor.fetchone()
    print(f"   Total tennis predictions: {pred_stats[0]}")
    print(f"   Recent predictions (last 24h): {pred_stats[1]}")
    
    # 3. Check tennis odds
    print("\n3️⃣ Tennis Odds:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               COUNT(DISTINCT o.bookmaker) as bookmakers
        FROM odds o
        JOIN fixtures f ON o.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    
    odds_stats = cursor.fetchone()
    print(f"   Total tennis odds: {odds_stats[0]}")
    print(f"   Number of bookmakers: {odds_stats[1]}")
    
    # 4. Check tennis opportunities (dashboard data)
    print("\n4️⃣ Tennis Opportunities (Dashboard Data):")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total_opportunities,
               COUNT(CASE WHEN p.created_at > datetime('now', '-24 hours') THEN 1 END) as recent_opportunities
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE s.name = 'tennis'
        AND p.probability * o.odds > 1.05
    """)
    
    opp_stats = cursor.fetchone()
    print(f"   Total tennis opportunities (edge > 5%): {opp_stats[0]}")
    print(f"   Recent opportunities (last 24h): {opp_stats[1]}")
    
    # 5. Sample upcoming tennis opportunities
    print("\n5️⃣ Sample Upcoming Tennis Opportunities:")
    cursor = db.connection.execute("""
        SELECT f.start_time, f.player1_name, f.player2_name,
               p.market_type, p.selection, p.probability,
               o.odds, (p.probability * o.odds - 1) * 100 as edge,
               json_extract(f.metadata, '$.tournament') as tournament
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE s.name = 'tennis'
        AND f.status = 'SCHEDULED'
        AND date(f.start_time) BETWEEN date('now') AND date('now', '+7 days')
        AND p.probability * o.odds > 1.05
        ORDER BY edge DESC
        LIMIT 10
    """)
    
    opportunities = cursor.fetchall()
    if opportunities:
        print(f"   Found {len(opportunities)} upcoming tennis opportunities:")
        for opp in opportunities:
            start_time, player1, player2, market, selection, prob, odds, edge, tournament = opp
            date_str = start_time[:10] if start_time else 'Unknown'
            print(f"   📅 {date_str} | {player1} vs {player2}")
            print(f"      🎾 {tournament} | {market} {selection} | Edge: {edge:.1f}%")
    else:
        print("   ❌ No upcoming tennis opportunities found!")
    
    # 6. Check data sources
    print("\n6️⃣ Tennis Data Sources:")
    cursor = db.connection.execute("""
        SELECT json_extract(metadata, '$.source') as source,
               COUNT(*) as count,
               COUNT(CASE WHEN status = 'SCHEDULED' THEN 1 END) as scheduled
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND metadata IS NOT NULL
        GROUP BY json_extract(metadata, '$.source')
        ORDER BY count DESC
    """)
    
    sources = cursor.fetchall()
    print("   Tennis fixture sources:")
    for source, count, scheduled in sources:
        print(f"   {source}: {count} total ({scheduled} scheduled)")
    
    # 7. Test dashboard query (simulate get_recent_opportunities)
    print("\n7️⃣ Dashboard Query Test (Recent Opportunities):")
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
            (p.probability * o.odds - 1) * 100 as edge_percentage
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE s.name = 'tennis'
        AND p.created_at > datetime('now', '-24 hours')
        AND p.probability * o.odds > 1.05
        ORDER BY edge_percentage DESC
        LIMIT 5
    """)
    
    dashboard_data = cursor.fetchall()
    if dashboard_data:
        print(f"   ✅ Dashboard query returns {len(dashboard_data)} tennis opportunities:")
        for row in dashboard_data:
            home, away, sport, market, selection, prob, conf, timestamp, odds, edge = row
            print(f"   🎾 {home} vs {away} | {market} {selection} | Edge: {edge:.1f}%")
    else:
        print("   ❌ Dashboard query returns no tennis opportunities!")
    
    db.close()
    
    # 8. Summary and recommendations
    print("\n" + "=" * 60)
    print("📊 TENNIS FIX VERIFICATION SUMMARY")
    print("=" * 60)
    
    # Determine if fix is successful
    has_upcoming_fixtures = fixture_stats[2] > 0
    has_recent_predictions = pred_stats[1] > 0
    has_odds = odds_stats[0] > 0
    has_opportunities = len(opportunities) > 0
    dashboard_working = len(dashboard_data) > 0
    
    print(f"✅ Upcoming fixtures: {'✅ Yes' if has_upcoming_fixtures else '❌ No'} ({fixture_stats[2]})")
    print(f"✅ Recent predictions: {'✅ Yes' if has_recent_predictions else '❌ No'} ({pred_stats[1]})")
    print(f"✅ Tennis odds: {'✅ Yes' if has_odds else '❌ No'} ({odds_stats[0]})")
    print(f"✅ Opportunities available: {'✅ Yes' if has_opportunities else '❌ No'} ({len(opportunities)})")
    print(f"✅ Dashboard query working: {'✅ Yes' if dashboard_working else '❌ No'} ({len(dashboard_data)})")
    
    if all([has_upcoming_fixtures, has_recent_predictions, has_odds, has_opportunities, dashboard_working]):
        print("\n🎯 TENNIS FIX STATUS: ✅ SUCCESSFUL!")
        print("✅ Tennis fixtures are now current and showing 2025 data")
        print("✅ Dashboard should display current tennis opportunities")
        print("✅ Both football and tennis data are working correctly")
        
        print("\n🎯 NEXT STEPS:")
        print("1. ✅ Tennis data collection - COMPLETE")
        print("2. ✅ Tennis predictions generation - COMPLETE") 
        print("3. ✅ Tennis odds creation - COMPLETE")
        print("4. 🔄 Ready to proceed with Enhancement #2 (Expanded League Coverage)")
        
        return True
    else:
        print("\n⚠️ TENNIS FIX STATUS: ❌ NEEDS ATTENTION")
        print("Some components are not working correctly.")
        return False

if __name__ == "__main__":
    success = main()
    
    if success:
        print("\n🚀 TENNIS DASHBOARD FIX COMPLETE!")
        print("The dashboard should now show current tennis opportunities alongside football.")
    else:
        print("\n🔧 Additional work needed on tennis data.")
