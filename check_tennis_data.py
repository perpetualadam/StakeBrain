#!/usr/bin/env python3
"""Check tennis data structure for model training."""

import sys
from pathlib import Path
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Check tennis data structure."""
    print("🎾 Checking Tennis Data Structure")
    print("=" * 40)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # Check tennis fixtures
    print("📊 Tennis fixtures sample:")
    cursor = db.connection.execute("""
        SELECT f.start_time, f.player1_name, f.player2_name, f.status, f.result, f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        LIMIT 5
    """)
    for row in cursor.fetchall():
        print(f"   {row}")
    
    # Check status distribution
    print("\n📊 Tennis fixtures by status:")
    cursor = db.connection.execute("""
        SELECT f.status, COUNT(*) as count
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        GROUP BY f.status
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]}: {row[1]}")
    
    # Check if we have results/scores
    print("\n📊 Tennis fixtures with results:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               SUM(CASE WHEN f.result IS NOT NULL THEN 1 ELSE 0 END) as with_result,
               SUM(CASE WHEN f.metadata IS NOT NULL THEN 1 ELSE 0 END) as with_metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
    """)
    row = cursor.fetchone()
    print(f"   Total: {row[0]}")
    print(f"   With result: {row[1]}")
    print(f"   With metadata: {row[2]}")
    
    # Check metadata structure
    print("\n📊 Sample metadata:")
    cursor = db.connection.execute("""
        SELECT f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND f.metadata IS NOT NULL
        LIMIT 3
    """)
    for row in cursor.fetchall():
        try:
            metadata = json.loads(row[0])
            print(f"   {metadata}")
        except:
            print(f"   {row[0]}")
    
    db.close()

if __name__ == "__main__":
    main()
