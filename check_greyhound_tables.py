#!/usr/bin/env python3
"""
Check the seven greyhound statistics tables in the database.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def main():
    db = StakeBrainDB('data/stakebrain_production.db')

    # Get all greyhound table names
    cursor = db.connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'greyhound_%' ORDER BY name")
    tables = cursor.fetchall()

    print('🗄️  GREYHOUND STATISTICS TABLES')
    print('=' * 50)
    print(f'Database location: data/stakebrain_production.db')
    print(f'Total greyhound tables: {len(tables)}')

    for table in tables:
        table_name = table[0]
        print(f'\n📊 {table_name.upper()}')
        print('-' * 40)
        
        # Get table schema
        cursor = db.connection.execute(f'PRAGMA table_info({table_name})')
        columns = cursor.fetchall()
        
        print('Columns:')
        for col in columns:
            print(f'  • {col[1]} ({col[2]})')
        
        # Get record count
        cursor = db.connection.execute(f'SELECT COUNT(*) FROM {table_name}')
        count = cursor.fetchone()[0]
        print(f'Records: {count}')
        
        # Show sample data if any exists
        if count > 0:
            cursor = db.connection.execute(f'SELECT * FROM {table_name} LIMIT 2')
            rows = cursor.fetchall()
            if rows:
                print('Sample data:')
                for i, row in enumerate(rows):
                    # Truncate long data for readability
                    truncated_row = []
                    for item in row:
                        if isinstance(item, str) and len(item) > 50:
                            truncated_row.append(item[:47] + '...')
                        else:
                            truncated_row.append(item)
                    print(f'  Row {i+1}: {truncated_row}')

    print(f'\n📍 Database File Location:')
    print(f'   Full path: {Path("data/stakebrain_production.db").absolute()}')
    
    # Check if we can access the database file
    db_path = Path('data/stakebrain_production.db')
    if db_path.exists():
        size_mb = db_path.stat().st_size / (1024 * 1024)
        print(f'   File size: {size_mb:.2f} MB')
        print(f'   ✅ Database file accessible')
    else:
        print(f'   ❌ Database file not found')

    db.close()

if __name__ == "__main__":
    main()
