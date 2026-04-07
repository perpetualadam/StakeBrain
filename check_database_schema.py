#!/usr/bin/env python3
"""
Check the database schema and find soccer data.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def check_database_schema():
    """Check what tables exist in the database."""
    print("🗄️ DATABASE SCHEMA ANALYSIS")
    print("=" * 80)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    try:
        # Get all tables
        cursor = db.connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cursor.fetchall()
        
        print(f"📊 Total tables: {len(tables)}")
        print(f"📋 Available tables:")
        for table in tables:
            print(f"   - {table[0]}")
        
        # Check if there are any soccer-related tables
        print(f"\n⚽ SOCCER DATA TABLES:")
        soccer_tables = [t[0] for t in tables if 'soccer' in t[0].lower()]
        if soccer_tables:
            for table in soccer_tables:
                cursor = db.connection.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                print(f"   {table}: {count} records")
        else:
            print("   ❌ No soccer-specific tables found")
        
        # Check sports table if it exists
        if any('sports' in t[0].lower() for t in tables):
            print(f"\n🏆 SPORTS TABLE:")
            cursor = db.connection.execute("SELECT * FROM sports LIMIT 5")
            for row in cursor.fetchall():
                print(f"   {row}")
        
        # Check teams table if it exists
        if any('teams' in t[0].lower() for t in tables):
            print(f"\n👥 TEAMS TABLE (sample):")
            cursor = db.connection.execute("SELECT * FROM teams LIMIT 5")
            for row in cursor.fetchall():
                print(f"   {row}")
            
            # Count teams
            cursor = db.connection.execute("SELECT COUNT(*) FROM teams")
            team_count = cursor.fetchone()[0]
            print(f"   Total teams: {team_count}")
        
        # Look for any table that might contain match data
        print(f"\n🔍 SEARCHING FOR MATCH DATA:")
        for table_name in [t[0] for t in tables]:
            try:
                # Get table schema
                cursor = db.connection.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                column_names = [col[1] for col in columns]
                
                # Check if this looks like a match table
                match_indicators = ['home_team', 'away_team', 'home_score', 'away_score', 'date', 'match']
                if any(indicator in ' '.join(column_names).lower() for indicator in match_indicators):
                    print(f"   📋 {table_name} (potential match data):")
                    print(f"      Columns: {', '.join(column_names)}")
                    
                    cursor = db.connection.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    print(f"      Records: {count}")
                    
                    if count > 0:
                        cursor = db.connection.execute(f"SELECT * FROM {table_name} LIMIT 3")
                        sample_rows = cursor.fetchall()
                        for i, row in enumerate(sample_rows, 1):
                            print(f"      Sample {i}: {row}")
                    
            except Exception as e:
                print(f"   ⚠️ Error checking {table_name}: {e}")
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

def main():
    """Main function."""
    check_database_schema()

if __name__ == "__main__":
    main()
