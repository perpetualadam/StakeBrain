#!/usr/bin/env python3
"""
Analyze the current soccer data in the StakeBrain database.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def analyze_soccer_data():
    """Analyze soccer data in the database."""
    print("🔍 SOCCER DATA ANALYSIS")
    print("=" * 80)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    try:
        # Check total soccer matches
        cursor = db.connection.execute('SELECT COUNT(*) FROM matches WHERE sport = ?', ('soccer',))
        total_matches = cursor.fetchone()[0]
        print(f"📊 Total soccer matches: {total_matches:,}")
        
        if total_matches == 0:
            print("❌ No soccer matches found in database!")
            return
        
        # Check date range
        cursor = db.connection.execute('SELECT MIN(date), MAX(date) FROM matches WHERE sport = ?', ('soccer',))
        min_date, max_date = cursor.fetchone()
        print(f"📅 Date range: {min_date} to {max_date}")
        
        # Check recent matches (last 30 days)
        cursor = db.connection.execute(
            'SELECT COUNT(*) FROM matches WHERE sport = ? AND date >= date("now", "-30 days")', 
            ('soccer',)
        )
        recent_count = cursor.fetchone()[0]
        print(f"🕒 Matches in last 30 days: {recent_count}")
        
        # Check future matches
        cursor = db.connection.execute(
            'SELECT COUNT(*) FROM matches WHERE sport = ? AND date > date("now")', 
            ('soccer',)
        )
        future_count = cursor.fetchone()[0]
        print(f"🔮 Future matches: {future_count}")
        
        # Check today's date for reference
        today = datetime.now().strftime('%Y-%m-%d')
        print(f"📆 Today's date: {today}")
        
        # Sample recent matches
        print(f"\n📋 SAMPLE RECENT MATCHES:")
        cursor = db.connection.execute(
            'SELECT date, home_team, away_team, league FROM matches WHERE sport = ? ORDER BY date DESC LIMIT 5', 
            ('soccer',)
        )
        for i, row in enumerate(cursor.fetchall(), 1):
            print(f"   {i}. {row[0]} | {row[1]} vs {row[2]} | {row[3]}")
        
        # Sample future matches
        print(f"\n🔮 SAMPLE FUTURE MATCHES:")
        cursor = db.connection.execute(
            'SELECT date, home_team, away_team, league FROM matches WHERE sport = ? AND date > date("now") ORDER BY date ASC LIMIT 5', 
            ('soccer',)
        )
        future_matches = cursor.fetchall()
        if future_matches:
            for i, row in enumerate(future_matches, 1):
                print(f"   {i}. {row[0]} | {row[1]} vs {row[2]} | {row[3]}")
        else:
            print("   ❌ No future matches found")
        
        # Check data sources
        print(f"\n📡 DATA SOURCES:")
        cursor = db.connection.execute(
            'SELECT DISTINCT league FROM matches WHERE sport = ? ORDER BY league', 
            ('soccer',)
        )
        leagues = cursor.fetchall()
        for league in leagues:
            cursor = db.connection.execute(
                'SELECT COUNT(*) FROM matches WHERE sport = ? AND league = ?', 
                ('soccer', league[0])
            )
            count = cursor.fetchone()[0]
            print(f"   {league[0]}: {count} matches")
        
        # Check match status distribution
        print(f"\n📈 MATCH STATUS:")
        cursor = db.connection.execute(
            'SELECT status, COUNT(*) FROM matches WHERE sport = ? GROUP BY status ORDER BY COUNT(*) DESC', 
            ('soccer',)
        )
        statuses = cursor.fetchall()
        for status, count in statuses:
            print(f"   {status or 'NULL'}: {count} matches")
        
        # Check for matches with results vs fixtures
        cursor = db.connection.execute(
            'SELECT COUNT(*) FROM matches WHERE sport = ? AND home_score IS NOT NULL AND away_score IS NOT NULL', 
            ('soccer',)
        )
        completed_matches = cursor.fetchone()[0]
        
        cursor = db.connection.execute(
            'SELECT COUNT(*) FROM matches WHERE sport = ? AND (home_score IS NULL OR away_score IS NULL)', 
            ('soccer',)
        )
        fixture_matches = cursor.fetchone()[0]
        
        print(f"\n⚽ MATCH TYPES:")
        print(f"   Completed (with scores): {completed_matches}")
        print(f"   Fixtures (no scores): {fixture_matches}")
        
        # Check most recent data collection
        cursor = db.connection.execute(
            'SELECT MAX(created_at) FROM matches WHERE sport = ?', 
            ('soccer',)
        )
        last_created = cursor.fetchone()[0]
        print(f"\n🕐 Last data collection: {last_created}")
        
    except Exception as e:
        print(f"❌ Error analyzing data: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

def check_data_sources():
    """Check what data sources are configured and available."""
    print(f"\n🔧 DATA SOURCE CONFIGURATION")
    print("=" * 50)
    
    try:
        from config.settings import load_config
        config = load_config()
        
        # Check API configurations
        apis = config.get('apis', {})
        
        print("📡 Configured APIs:")
        for api_name, api_config in apis.items():
            if isinstance(api_config, dict):
                api_key = api_config.get('api_key', '')
                if api_key and api_key != 'your_api_key_here':
                    print(f"   ✅ {api_name}: Configured")
                else:
                    print(f"   ❌ {api_name}: Not configured")
            else:
                print(f"   ⚠️ {api_name}: Invalid configuration")
        
        # Check data collection settings
        data_collection = config.get('data_collection', {})
        print(f"\n⚙️ Data Collection Settings:")
        print(f"   Enabled: {data_collection.get('enabled', False)}")
        print(f"   Interval: {data_collection.get('interval_minutes', 'N/A')} minutes")
        
    except Exception as e:
        print(f"❌ Error checking configuration: {e}")

def main():
    """Main analysis function."""
    analyze_soccer_data()
    check_data_sources()
    
    print(f"\n🎯 SUMMARY & RECOMMENDATIONS")
    print("=" * 50)
    print("Based on the analysis above:")
    print("1. Check if future matches exist in the database")
    print("2. Verify data source configurations")
    print("3. Check when data was last collected")
    print("4. Identify if we need different data sources for upcoming fixtures")

if __name__ == "__main__":
    main()
