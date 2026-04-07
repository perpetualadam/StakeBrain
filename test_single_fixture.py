#!/usr/bin/env python3
"""
Test storing a single fixture to debug the issue.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from config.settings import load_config

def test_single_fixture():
    """Test storing a single fixture."""
    print("🧪 TESTING SINGLE FIXTURE STORAGE")
    print("=" * 60)
    
    config = load_config()
    db = StakeBrainDB(config['database']['path'])
    
    try:
        # Test data
        home_team = "Test Home Team"
        away_team = "Test Away Team"
        competition = "Test League"
        match_date = "2025-10-18T14:00:00Z"
        status = "TIMED"
        
        print(f"📊 Test fixture: {home_team} vs {away_team}")
        
        # Get or create sport
        cursor = db.connection.execute('SELECT id FROM sports WHERE name = ?', ('soccer',))
        sport_row = cursor.fetchone()
        if not sport_row:
            cursor = db.connection.execute('INSERT INTO sports (name) VALUES (?)', ('soccer',))
            sport_id = cursor.lastrowid
            print(f"   📝 Created sport: soccer (ID: {sport_id})")
        else:
            sport_id = sport_row[0]
            print(f"   ✅ Found sport: soccer (ID: {sport_id})")
        
        # Get or create league
        cursor = db.connection.execute('SELECT id FROM leagues WHERE name = ?', (competition,))
        league_row = cursor.fetchone()
        if not league_row:
            cursor = db.connection.execute('INSERT INTO leagues (name, sport_id) VALUES (?, ?)', (competition, sport_id))
            league_id = cursor.lastrowid
            print(f"   📝 Created league: {competition} (ID: {league_id})")
        else:
            league_id = league_row[0]
            print(f"   ✅ Found league: {competition} (ID: {league_id})")
        
        # Get or create home team
        cursor = db.connection.execute('SELECT id FROM teams WHERE name = ? AND sport_id = ?', (home_team, sport_id))
        home_team_row = cursor.fetchone()
        if not home_team_row:
            cursor = db.connection.execute('''
                INSERT INTO teams (name, sport_id, created_at) VALUES (?, ?, ?)
            ''', (home_team, sport_id, datetime.now().isoformat()))
            home_team_id = cursor.lastrowid
            print(f"   📝 Created home team: {home_team} (ID: {home_team_id})")
        else:
            home_team_id = home_team_row[0]
            print(f"   ✅ Found home team: {home_team} (ID: {home_team_id})")
        
        # Get or create away team
        cursor = db.connection.execute('SELECT id FROM teams WHERE name = ? AND sport_id = ?', (away_team, sport_id))
        away_team_row = cursor.fetchone()
        if not away_team_row:
            cursor = db.connection.execute('''
                INSERT INTO teams (name, sport_id, created_at) VALUES (?, ?, ?)
            ''', (away_team, sport_id, datetime.now().isoformat()))
            away_team_id = cursor.lastrowid
            print(f"   📝 Created away team: {away_team} (ID: {away_team_id})")
        else:
            away_team_id = away_team_row[0]
            print(f"   ✅ Found away team: {away_team} (ID: {away_team_id})")
        
        # Check if fixture already exists
        cursor = db.connection.execute('''
            SELECT id FROM fixtures 
            WHERE home_team_id = ? AND away_team_id = ? AND start_time = ?
        ''', (home_team_id, away_team_id, match_date))
        
        existing = cursor.fetchone()
        if existing:
            print(f"   ⏭️ Fixture already exists (ID: {existing[0]})")
            return True
        
        # Insert new fixture
        print(f"   💾 Inserting fixture...")
        cursor = db.connection.execute('''
            INSERT INTO fixtures (
                sport_id, league_id, home_team_id, away_team_id, 
                start_time, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            sport_id, league_id, home_team_id, away_team_id,
            match_date, status, datetime.now().isoformat(), datetime.now().isoformat()
        ))
        
        fixture_id = cursor.lastrowid
        db.connection.commit()
        
        print(f"   ✅ SUCCESS: Fixture stored (ID: {fixture_id})")
        
        # Verify it was stored
        cursor = db.connection.execute('''
            SELECT f.id, h.name, a.name, f.start_time, f.status
            FROM fixtures f
            JOIN teams h ON f.home_team_id = h.id
            JOIN teams a ON f.away_team_id = a.id
            WHERE f.id = ?
        ''', (fixture_id,))
        
        result = cursor.fetchone()
        if result:
            print(f"   ✅ VERIFIED: {result[1]} vs {result[2]} on {result[3]} ({result[4]})")
            return True
        else:
            print(f"   ❌ VERIFICATION FAILED: Fixture not found")
            return False
            
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        db.close()

def main():
    """Main test function."""
    success = test_single_fixture()
    
    if success:
        print(f"\n🎉 SUCCESS: Single fixture storage works!")
        print("The issue must be in the API data processing logic.")
    else:
        print(f"\n❌ FAILED: Basic fixture storage is broken.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
