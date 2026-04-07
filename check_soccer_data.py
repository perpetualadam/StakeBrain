#!/usr/bin/env python3
"""Check soccer data structure for model training."""

import sys
from pathlib import Path
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    """Check soccer data structure."""
    print("⚽ Checking Soccer Data Structure")
    print("=" * 40)
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # Check soccer fixtures
    print("📊 Soccer fixtures sample:")
    cursor = db.connection.execute("""
        SELECT f.start_time, f.home_score, f.away_score, f.status, f.metadata,
               ht.name as home_team, at.name as away_team
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE s.name = 'soccer'
        LIMIT 5
    """)
    for row in cursor.fetchall():
        print(f"   Date: {row[0]}")
        print(f"   Teams: {row[5]} vs {row[6]}")
        print(f"   Scores: {row[1]} - {row[2]}")
        print(f"   Status: {row[3]}")
        if row[4]:
            try:
                metadata = json.loads(row[4])
                print(f"   Metadata keys: {list(metadata.keys())}")
                if 'FTHG' in metadata:
                    print(f"   Goals: {metadata['FTHG']} - {metadata['FTAG']}")
            except:
                print(f"   Metadata: {row[4][:100]}...")
        print("   ---")
    
    # Check status distribution
    print("\n📊 Soccer fixtures by status:")
    cursor = db.connection.execute("""
        SELECT f.status, COUNT(*) as count
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'soccer'
        GROUP BY f.status
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]}: {row[1]}")
    
    # Check if we have scores
    print("\n📊 Soccer fixtures with scores:")
    cursor = db.connection.execute("""
        SELECT COUNT(*) as total,
               SUM(CASE WHEN f.home_score IS NOT NULL THEN 1 ELSE 0 END) as with_home_score,
               SUM(CASE WHEN f.away_score IS NOT NULL THEN 1 ELSE 0 END) as with_away_score,
               SUM(CASE WHEN f.metadata IS NOT NULL THEN 1 ELSE 0 END) as with_metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'soccer'
    """)
    row = cursor.fetchone()
    print(f"   Total: {row[0]}")
    print(f"   With home_score: {row[1]}")
    print(f"   With away_score: {row[2]}")
    print(f"   With metadata: {row[3]}")
    
    # Check metadata structure for finished matches
    print("\n📊 Sample metadata from finished matches:")
    cursor = db.connection.execute("""
        SELECT f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'soccer'
        AND f.status = 'FINISHED'
        AND f.metadata IS NOT NULL
        LIMIT 3
    """)
    for row in cursor.fetchall():
        try:
            metadata = json.loads(row[0])
            print(f"   Keys: {list(metadata.keys())}")
            # Look for goal data
            goal_keys = [k for k in metadata.keys() if 'goal' in k.lower() or k in ['FTHG', 'FTAG', 'FTR']]
            if goal_keys:
                print(f"   Goal data: {[(k, metadata[k]) for k in goal_keys]}")
            else:
                print(f"   Sample data: {dict(list(metadata.items())[:5])}")
        except Exception as e:
            print(f"   Error parsing: {e}")
        print("   ---")
    
    db.close()

if __name__ == "__main__":
    main()
