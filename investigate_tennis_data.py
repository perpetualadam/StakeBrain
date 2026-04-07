#!/usr/bin/env python3
"""
Investigate tennis data collection system to understand why fixtures are showing 2022 data.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Investigate tennis data issues."""
    print("🎾 INVESTIGATING TENNIS DATA ISSUES")
    print("=" * 60)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # 1. Check tennis sport and league setup
    print("1️⃣ Tennis Sport & League Setup:")
    cursor = db.connection.execute("""
        SELECT s.id, s.name, l.id, l.name, l.country
        FROM sports s
        LEFT JOIN leagues l ON s.id = l.sport_id
        WHERE s.name = 'tennis'
    """)
    tennis_setup = cursor.fetchall()
    for row in tennis_setup:
        print(f"   Sport: {row[1]} (ID: {row[0]}) | League: {row[3]} (ID: {row[2]}) | Country: {row[4]}")

    if not tennis_setup:
        print("   ❌ No tennis sport found in database!")
        return
    
    # 2. Check total tennis fixtures
    print("\n2️⃣ Tennis Fixtures Overview:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               MIN(start_time) as earliest,
               MAX(start_time) as latest,
               COUNT(CASE WHEN status = 'SCHEDULED' THEN 1 END) as scheduled,
               COUNT(CASE WHEN status = 'FINISHED' THEN 1 END) as finished
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    overview = cursor.fetchone()
    print(f"   Total fixtures: {overview[0]}")
    print(f"   Date range: {overview[1]} to {overview[2]}")
    print(f"   Scheduled: {overview[3]} | Finished: {overview[4]}")
    
    # 3. Check fixtures by year
    print("\n3️⃣ Tennis Fixtures by Year:")
    cursor = db.connection.execute("""
        SELECT strftime('%Y', start_time) as year,
               COUNT(*) as count,
               COUNT(CASE WHEN status = 'SCHEDULED' THEN 1 END) as scheduled,
               COUNT(CASE WHEN status = 'FINISHED' THEN 1 END) as finished
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        GROUP BY strftime('%Y', start_time)
        ORDER BY year DESC
    """)
    yearly_data = cursor.fetchall()
    for row in yearly_data:
        print(f"   {row[0]}: {row[1]} total ({row[2]} scheduled, {row[3]} finished)")
    
    # 4. Check upcoming tennis fixtures (next 30 days)
    print("\n4️⃣ Upcoming Tennis Fixtures (Next 30 Days):")
    today = datetime.now().strftime('%Y-%m-%d')
    future_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
    
    cursor = db.connection.execute("""
        SELECT f.start_time, f.player1_name, f.player2_name, f.status, l.name as league
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        JOIN leagues l ON f.league_id = l.id
        WHERE s.name = 'tennis'
        AND date(f.start_time) BETWEEN ? AND ?
        ORDER BY f.start_time
        LIMIT 10
    """, (today, future_date))
    
    upcoming = cursor.fetchall()
    if upcoming:
        print(f"   Found {len(upcoming)} upcoming tennis fixtures:")
        for row in upcoming:
            print(f"   {row[0]} | {row[1]} vs {row[2]} | {row[3]} | {row[4]}")
    else:
        print("   ❌ No upcoming tennis fixtures found!")
    
    # 5. Check tennis predictions
    print("\n5️⃣ Tennis Predictions:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               MIN(p.created_at) as earliest_prediction,
               MAX(p.created_at) as latest_prediction
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    pred_overview = cursor.fetchone()
    print(f"   Total predictions: {pred_overview[0]}")
    if pred_overview[0] > 0:
        print(f"   Prediction date range: {pred_overview[1]} to {pred_overview[2]}")
    
    # 6. Check tennis opportunities (recent)
    print("\n6️⃣ Recent Tennis Opportunities:")
    cursor = db.connection.execute("""
        SELECT f.start_time, f.player1_name, f.player2_name, 
               p.market_type, p.selection, p.probability,
               o.odds, (p.probability * o.odds - 1) * 100 as edge
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE s.name = 'tennis'
        AND p.created_at > datetime('now', '-7 days')
        ORDER BY p.created_at DESC
        LIMIT 5
    """)
    
    recent_opps = cursor.fetchall()
    if recent_opps:
        print(f"   Found {len(recent_opps)} recent tennis opportunities:")
        for row in recent_opps:
            edge = row[7] if row[7] else 0
            print(f"   {row[0]} | {row[1]} vs {row[2]} | {row[3]} {row[4]} | Prob: {row[5]:.3f} | Odds: {row[6]} | Edge: {edge:.1f}%")
    else:
        print("   ❌ No recent tennis opportunities found!")
    
    # 7. Check tennis data sources
    print("\n7️⃣ Tennis Data Sources:")
    cursor = db.connection.execute("""
        SELECT DISTINCT json_extract(metadata, '$.source') as source,
               COUNT(*) as count
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND metadata IS NOT NULL
        GROUP BY json_extract(metadata, '$.source')
    """)
    
    sources = cursor.fetchall()
    if sources:
        print("   Data sources found:")
        for row in sources:
            print(f"   {row[0]}: {row[1]} fixtures")
    else:
        print("   ❌ No metadata sources found!")
    
    # 8. Sample recent tennis fixture metadata
    print("\n8️⃣ Sample Tennis Fixture Metadata:")
    cursor = db.connection.execute("""
        SELECT f.start_time, f.player1_name, f.player2_name, f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND f.metadata IS NOT NULL
        ORDER BY f.start_time DESC
        LIMIT 3
    """)
    
    samples = cursor.fetchall()
    for row in samples:
        try:
            metadata = json.loads(row[3])
            print(f"   {row[0]} | {row[1]} vs {row[2]}")
            print(f"      Source: {metadata.get('source', 'unknown')}")
            print(f"      Tournament: {metadata.get('tournament', 'unknown')}")
            print(f"      Surface: {metadata.get('surface', 'unknown')}")
        except:
            print(f"   {row[0]} | {row[1]} vs {row[2]} | Invalid metadata")
    
    db.close()
    
    print("\n" + "=" * 60)
    print("🔍 INVESTIGATION COMPLETE")

if __name__ == "__main__":
    main()
