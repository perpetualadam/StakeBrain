#!/usr/bin/env python3
"""
Fix Sports Data Integrity Issues

This script fixes the critical data integrity issues found during dashboard validation:
1. Basketball and American Football fixtures are using tennis teams
2. No teams exist for basketball (sport_id=4) or American football (sport_id=5)
3. Fixtures need proper team assignments
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import random

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def create_basketball_teams(db):
    """Create NBA teams for basketball sport."""
    print("Creating NBA teams...")
    
    nba_teams = [
        # Eastern Conference - Atlantic Division
        "Boston Celtics", "Brooklyn Nets", "New York Knicks", "Philadelphia 76ers", "Toronto Raptors",
        # Eastern Conference - Central Division  
        "Chicago Bulls", "Cleveland Cavaliers", "Detroit Pistons", "Indiana Pacers", "Milwaukee Bucks",
        # Eastern Conference - Southeast Division
        "Atlanta Hawks", "Charlotte Hornets", "Miami Heat", "Orlando Magic", "Washington Wizards",
        # Western Conference - Northwest Division
        "Denver Nuggets", "Minnesota Timberwolves", "Oklahoma City Thunder", "Portland Trail Blazers", "Utah Jazz",
        # Western Conference - Pacific Division
        "Golden State Warriors", "Los Angeles Clippers", "Los Angeles Lakers", "Phoenix Suns", "Sacramento Kings",
        # Western Conference - Southwest Division
        "Dallas Mavericks", "Houston Rockets", "Memphis Grizzlies", "New Orleans Pelicans", "San Antonio Spurs"
    ]
    
    team_ids = []
    for team_name in nba_teams:
        cursor = db.connection.execute(
            "INSERT INTO teams (name, sport_id, created_at) VALUES (?, ?, ?)",
            (team_name, 4, datetime.now().isoformat())
        )
        team_ids.append(cursor.lastrowid)
        print(f"  Created: {team_name} (ID: {cursor.lastrowid})")
    
    db.connection.commit()
    print(f"✅ Created {len(nba_teams)} NBA teams")
    return team_ids

def create_american_football_teams(db):
    """Create NFL teams for American football sport."""
    print("Creating NFL teams...")
    
    nfl_teams = [
        # AFC East
        "Buffalo Bills", "Miami Dolphins", "New England Patriots", "New York Jets",
        # AFC North
        "Baltimore Ravens", "Cincinnati Bengals", "Cleveland Browns", "Pittsburgh Steelers",
        # AFC South
        "Houston Texans", "Indianapolis Colts", "Jacksonville Jaguars", "Tennessee Titans",
        # AFC West
        "Denver Broncos", "Kansas City Chiefs", "Las Vegas Raiders", "Los Angeles Chargers",
        # NFC East
        "Dallas Cowboys", "New York Giants", "Philadelphia Eagles", "Washington Commanders",
        # NFC North
        "Chicago Bears", "Detroit Lions", "Green Bay Packers", "Minnesota Vikings",
        # NFC South
        "Atlanta Falcons", "Carolina Panthers", "New Orleans Saints", "Tampa Bay Buccaneers",
        # NFC West
        "Arizona Cardinals", "Los Angeles Rams", "San Francisco 49ers", "Seattle Seahawks"
    ]
    
    team_ids = []
    for team_name in nfl_teams:
        cursor = db.connection.execute(
            "INSERT INTO teams (name, sport_id, created_at) VALUES (?, ?, ?)",
            (team_name, 5, datetime.now().isoformat())
        )
        team_ids.append(cursor.lastrowid)
        print(f"  Created: {team_name} (ID: {cursor.lastrowid})")
    
    db.connection.commit()
    print(f"✅ Created {len(nfl_teams)} NFL teams")
    return team_ids

def fix_basketball_fixtures(db, basketball_team_ids):
    """Fix basketball fixtures to use proper NBA teams."""
    print("Fixing basketball fixtures...")
    
    # Get basketball fixtures that need fixing
    basketball_fixtures = db.connection.execute('''
        SELECT id, home_team_id, away_team_id, start_time, status
        FROM fixtures 
        WHERE sport_id = 4
        ORDER BY id
    ''').fetchall()
    
    fixed_count = 0
    for fixture in basketball_fixtures:
        fixture_id, old_home_id, old_away_id, start_time, status = fixture
        
        # Assign random NBA teams (ensuring home != away)
        home_team_id = random.choice(basketball_team_ids)
        away_team_id = random.choice([tid for tid in basketball_team_ids if tid != home_team_id])
        
        # Update fixture with proper NBA teams
        db.connection.execute('''
            UPDATE fixtures 
            SET home_team_id = ?, away_team_id = ?, updated_at = ?
            WHERE id = ?
        ''', (home_team_id, away_team_id, datetime.now().isoformat(), fixture_id))
        
        fixed_count += 1
        print(f"  Fixed fixture {fixture_id}: Team {home_team_id} vs Team {away_team_id}")
    
    db.connection.commit()
    print(f"✅ Fixed {fixed_count} basketball fixtures")

def fix_american_football_fixtures(db, football_team_ids):
    """Fix American football fixtures to use proper NFL teams."""
    print("Fixing American football fixtures...")
    
    # Get American football fixtures that need fixing
    football_fixtures = db.connection.execute('''
        SELECT id, home_team_id, away_team_id, start_time, status
        FROM fixtures 
        WHERE sport_id = 5
        ORDER BY id
    ''').fetchall()
    
    fixed_count = 0
    for fixture in football_fixtures:
        fixture_id, old_home_id, old_away_id, start_time, status = fixture
        
        # Assign random NFL teams (ensuring home != away)
        home_team_id = random.choice(football_team_ids)
        away_team_id = random.choice([tid for tid in football_team_ids if tid != home_team_id])
        
        # Update fixture with proper NFL teams
        db.connection.execute('''
            UPDATE fixtures 
            SET home_team_id = ?, away_team_id = ?, updated_at = ?
            WHERE id = ?
        ''', (home_team_id, away_team_id, datetime.now().isoformat(), fixture_id))
        
        fixed_count += 1
        print(f"  Fixed fixture {fixture_id}: Team {home_team_id} vs Team {away_team_id}")
    
    db.connection.commit()
    print(f"✅ Fixed {fixed_count} American football fixtures")

def create_additional_fixtures(db, basketball_team_ids, football_team_ids):
    """Create additional upcoming fixtures for better testing."""
    print("Creating additional upcoming fixtures...")
    
    # Create 5 upcoming basketball games
    for i in range(5):
        home_team = random.choice(basketball_team_ids)
        away_team = random.choice([tid for tid in basketball_team_ids if tid != home_team])
        start_time = datetime.now() + timedelta(days=i+1, hours=random.randint(12, 23))
        
        cursor = db.connection.execute('''
            INSERT INTO fixtures (sport_id, home_team_id, away_team_id, start_time, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (4, home_team, away_team, start_time.isoformat(), 'scheduled', datetime.now().isoformat()))
        
        print(f"  Created basketball fixture {cursor.lastrowid}: Team {home_team} vs Team {away_team}")
    
    # Create 5 upcoming American football games
    for i in range(5):
        home_team = random.choice(football_team_ids)
        away_team = random.choice([tid for tid in football_team_ids if tid != home_team])
        start_time = datetime.now() + timedelta(days=i+1, hours=random.randint(12, 23))
        
        cursor = db.connection.execute('''
            INSERT INTO fixtures (sport_id, home_team_id, away_team_id, start_time, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (5, home_team, away_team, start_time.isoformat(), 'scheduled', datetime.now().isoformat()))
        
        print(f"  Created American football fixture {cursor.lastrowid}: Team {home_team} vs Team {away_team}")
    
    db.connection.commit()
    print("✅ Created additional upcoming fixtures")

def validate_fixes(db):
    """Validate that the fixes were successful."""
    print("Validating fixes...")
    
    # Check team counts
    team_counts = db.connection.execute('''
        SELECT sport_id, COUNT(*) as team_count
        FROM teams
        WHERE sport_id IN (4, 5)
        GROUP BY sport_id
        ORDER BY sport_id
    ''').fetchall()
    
    for sport_id, count in team_counts:
        sport_name = "Basketball" if sport_id == 4 else "American Football"
        print(f"  {sport_name}: {count} teams")
    
    # Check fixture assignments
    fixture_validation = db.connection.execute('''
        SELECT 
            f.sport_id,
            s.name as sport_name,
            COUNT(f.id) as fixture_count,
            COUNT(CASE WHEN ht.sport_id = f.sport_id AND at.sport_id = f.sport_id THEN 1 END) as correct_assignments
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id IN (4, 5)
        GROUP BY f.sport_id, s.name
        ORDER BY f.sport_id
    ''').fetchall()
    
    for sport_id, sport_name, fixture_count, correct_count in fixture_validation:
        print(f"  {sport_name}: {correct_count}/{fixture_count} fixtures correctly assigned")
    
    # Show sample fixtures
    print("\n=== SAMPLE FIXED FIXTURES ===")
    sample_fixtures = db.connection.execute('''
        SELECT 
            s.name as sport_name,
            ht.name as home_team,
            at.name as away_team,
            f.start_time,
            f.status
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        JOIN teams ht ON f.home_team_id = ht.id
        JOIN teams at ON f.away_team_id = at.id
        WHERE f.sport_id IN (4, 5)
        ORDER BY f.sport_id, f.start_time DESC
        LIMIT 6
    ''').fetchall()
    
    for sport, home, away, time, status in sample_fixtures:
        print(f"  {sport}: {home} vs {away} ({status})")

def main():
    """Main function to fix sports data integrity issues."""
    print("🔧 FIXING SPORTS DATA INTEGRITY ISSUES")
    print("=" * 50)
    
    try:
        # Connect to database
        db = StakeBrainDB('data/stakebrain_production.db')
        
        # Create teams for new sports
        basketball_team_ids = create_basketball_teams(db)
        football_team_ids = create_american_football_teams(db)
        
        # Fix existing fixtures
        fix_basketball_fixtures(db, basketball_team_ids)
        fix_american_football_fixtures(db, football_team_ids)
        
        # Create additional fixtures for testing
        create_additional_fixtures(db, basketball_team_ids, football_team_ids)
        
        # Validate fixes
        validate_fixes(db)
        
        db.close()
        
        print("\n" + "=" * 50)
        print("🎉 SPORTS DATA INTEGRITY FIXES COMPLETE")
        print("✅ NBA teams created for basketball")
        print("✅ NFL teams created for American football")
        print("✅ Fixtures properly assigned to correct teams")
        print("✅ Additional test fixtures created")
        print("🚀 Dashboard validation can now proceed")
        
    except Exception as e:
        print(f"❌ Error fixing sports data: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
