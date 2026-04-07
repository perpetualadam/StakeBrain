#!/usr/bin/env python3
"""
Check the fixtures table schema.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def check_fixtures_schema():
    """Check fixtures table schema."""
    db = StakeBrainDB('data/stakebrain_production.db')
    
    print("FIXTURES TABLE SCHEMA:")
    cursor = db.connection.execute('PRAGMA table_info(fixtures)')
    columns = cursor.fetchall()
    
    for i, col in enumerate(columns):
        print(f"  {i}: {col[1]} ({col[2]}) - {'NOT NULL' if col[3] else 'NULL'} - Default: {col[4]}")
    
    print(f"\nTEAMS TABLE SCHEMA:")
    cursor = db.connection.execute('PRAGMA table_info(teams)')
    columns = cursor.fetchall()
    
    for i, col in enumerate(columns):
        print(f"  {i}: {col[1]} ({col[2]}) - {'NOT NULL' if col[3] else 'NULL'} - Default: {col[4]}")
    
    db.close()

if __name__ == "__main__":
    check_fixtures_schema()
