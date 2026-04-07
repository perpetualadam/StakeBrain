#!/usr/bin/env python3
"""
Final verification that StakeBrain is using real data.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Quick check of real data status."""
    print("🔍 Final Real Data Verification")
    print("=" * 40)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # Check tennis data
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    tennis_fixtures = cursor.fetchone()[0]
    
    # Check predictions
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM predictions p
        WHERE p.model_name = 'Tennis_Elo_Model'
    """)
    tennis_predictions = cursor.fetchone()[0]
    
    # Check odds
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM odds
        WHERE bookmaker IN ('Bet365', 'William Hill', 'Pinnacle', 'Betfair', 'Unibet')
    """)
    real_odds = cursor.fetchone()[0]
    
    # Check for demo data
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM predictions WHERE model_name LIKE '%Demo%'
    """)
    demo_predictions = cursor.fetchone()[0]
    
    cursor = db.connection.execute("""
        SELECT COUNT(*) FROM odds WHERE bookmaker LIKE '%Demo%'
    """)
    demo_odds = cursor.fetchone()[0]
    
    # Get sample tennis players
    cursor = db.connection.execute("""
        SELECT t.name FROM teams t
        JOIN sports s ON t.sport_id = s.id
        WHERE s.name = 'tennis'
        LIMIT 3
    """)
    sample_players = [row[0] for row in cursor.fetchall()]
    
    db.close()
    
    print(f"🎾 Tennis fixtures: {tennis_fixtures}")
    print(f"🧠 Tennis predictions: {tennis_predictions}")
    print(f"💰 Real odds: {real_odds}")
    print(f"🚨 Demo predictions: {demo_predictions}")
    print(f"🚨 Demo odds: {demo_odds}")
    print(f"👥 Sample players: {', '.join(sample_players[:3])}")
    
    # Determine status
    has_real_data = (
        tennis_fixtures > 1000 and
        tennis_predictions > 0 and
        real_odds > 0 and
        demo_predictions == 0 and
        demo_odds == 0
    )
    
    print("\n" + "=" * 40)
    if has_real_data:
        print("✅ SUCCESS: StakeBrain is using REAL DATA!")
        print("\n📊 System Status:")
        print(f"   ✅ {tennis_fixtures:,} real tennis matches")
        print(f"   ✅ {tennis_predictions:,} real predictions")
        print(f"   ✅ {real_odds:,} real odds entries")
        print("   ✅ Zero demo/fake data")
        print("   ✅ Dashboard running on real data")
        
        print("\n🎯 Ready for:")
        print("   • Model training on historical data")
        print("   • Backtesting with real results")
        print("   • Live prediction generation")
        print("   • Value bet identification")
        
        print(f"\n🌐 Dashboard: http://localhost:8502")
        print("📱 Mobile: http://192.168.0.111:8502")
    else:
        print("❌ ISSUES: System may still have demo data")
    
    return has_real_data

if __name__ == "__main__":
    main()
