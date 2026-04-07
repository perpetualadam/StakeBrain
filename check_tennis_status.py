#!/usr/bin/env python3
"""Check current tennis data status on dashboard."""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Check tennis data status."""
    print("TENNIS DATA STATUS CHECK")
    print("=" * 60)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # 1. Check tennis fixtures by date range
    print("1. Tennis fixtures by date range:")
    cursor = db.connection.execute('''
        SELECT 
            CASE 
                WHEN date(f.start_time) < date('now') THEN 'Past'
                WHEN date(f.start_time) = date('now') THEN 'Today'
                WHEN date(f.start_time) BETWEEN date('now', '+1 day') AND date('now', '+7 days') THEN 'Next 7 days'
                WHEN date(f.start_time) > date('now', '+7 days') THEN 'Future (>7 days)'
            END as date_range,
            COUNT(*) as count
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        GROUP BY date_range
        ORDER BY 
            CASE date_range
                WHEN 'Past' THEN 1
                WHEN 'Today' THEN 2
                WHEN 'Next 7 days' THEN 3
                WHEN 'Future (>7 days)' THEN 4
            END
    ''')
    for row in cursor.fetchall():
        print(f"   {row[0]}: {row[1]} fixtures")
    
    # 2. Check tennis predictions timing
    print("\n2. Tennis predictions timing:")
    cursor = db.connection.execute('''
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN p.created_at > datetime('now', '-24 hours') THEN 1 END) as last_24h,
            COUNT(CASE WHEN p.created_at > datetime('now', '-1 hour') THEN 1 END) as last_1h,
            MIN(p.created_at) as earliest,
            MAX(p.created_at) as latest
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    ''')
    row = cursor.fetchone()
    total, last_24h, last_1h, earliest, latest = row
    print(f"   Total predictions: {total}")
    print(f"   Last 24h: {last_24h}")
    print(f"   Last 1h: {last_1h}")
    print(f"   Date range: {earliest} to {latest}")
    
    # 3. Check tennis opportunities (dashboard query)
    print("\n3. Tennis opportunities for dashboard:")
    cursor = db.connection.execute('''
        SELECT COUNT(*) as count
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE s.name = 'tennis'
        AND p.created_at > datetime('now', '-24 hours')
        AND p.probability * o.odds > 1.05
    ''')
    opportunities = cursor.fetchone()[0]
    print(f"   Tennis opportunities (edge > 5%): {opportunities}")
    
    # 4. Sample upcoming tennis fixtures
    print("\n4. Sample upcoming tennis fixtures:")
    cursor = db.connection.execute('''
        SELECT f.start_time, f.player1_name, f.player2_name, f.status,
               json_extract(f.metadata, '$.tournament') as tournament
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND date(f.start_time) >= date('now')
        ORDER BY f.start_time ASC
        LIMIT 5
    ''')
    upcoming = cursor.fetchall()
    if upcoming:
        for row in upcoming:
            print(f"   {row[0]} | {row[1]} vs {row[2]} | {row[3]} | {row[4]}")
    else:
        print("   No upcoming tennis fixtures found")
    
    # 5. Check what dashboard would show
    print("\n5. Dashboard tennis opportunities:")
    opportunities_df = db.get_recent_opportunities(hours=24)
    tennis_opps = opportunities_df[opportunities_df['sport'] == 'tennis']
    print(f"   Tennis opportunities on dashboard: {len(tennis_opps)}")
    
    if len(tennis_opps) > 0:
        print("   Top 3 tennis opportunities:")
        for idx, row in tennis_opps.head(3).iterrows():
            print(f"      {row['home_team']} vs {row['away_team']} - {row['edge_percentage']:.1f}%")
    
    # 6. Check current time
    print(f"\n6. Current time: {datetime.now().isoformat()}")
    
    db.close()

if __name__ == "__main__":
    main()
