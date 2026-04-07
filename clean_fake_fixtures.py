#!/usr/bin/env python3
"""
Clean fake soccer fixtures and keep only real ones.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from config.settings import load_config

def clean_fake_fixtures():
    """Remove fake fixtures and keep only real ones."""
    print("🧹 CLEANING FAKE SOCCER FIXTURES")
    print("=" * 60)
    
    config = load_config()
    db = StakeBrainDB(config['database']['path'])
    
    try:
        # Get soccer sport ID
        cursor = db.connection.execute('SELECT id FROM sports WHERE name = ?', ('soccer',))
        sport_row = cursor.fetchone()
        if not sport_row:
            print("❌ Soccer sport not found")
            return False
        
        sport_id = sport_row[0]
        
        # Count total soccer fixtures before cleanup
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures WHERE sport_id = ?
        ''', (sport_id,))
        total_before = cursor.fetchone()[0]
        print(f"📊 Total soccer fixtures before cleanup: {total_before}")
        
        # Identify fake fixtures by impossible team combinations
        fake_patterns = [
            # Cross-league impossible matchups
            ('Tottenham%', '%Valencia%'),
            ('Arsenal%', '%Lyon%'),
            ('Real Oviedo%', '%Metz%'),
            ('%PSV%', '%Galatasaray%'),
            ('Everton%', '%Metz%'),
            ('Darmstadt%', '%Bayern Munich%'),
            ('Las Palmas%', '%Girona%'),
            # Add more patterns as needed
        ]
        
        fake_fixtures_removed = 0
        
        for home_pattern, away_pattern in fake_patterns:
            cursor = db.connection.execute('''
                DELETE FROM fixtures 
                WHERE sport_id = ? 
                AND id IN (
                    SELECT f.id FROM fixtures f
                    JOIN teams h ON f.home_team_id = h.id
                    JOIN teams a ON f.away_team_id = a.id
                    WHERE f.sport_id = ?
                    AND (
                        (h.name LIKE ? AND a.name LIKE ?) OR
                        (h.name LIKE ? AND a.name LIKE ?)
                    )
                )
            ''', (sport_id, sport_id, home_pattern, away_pattern, away_pattern, home_pattern))
            
            removed = cursor.rowcount
            if removed > 0:
                fake_fixtures_removed += removed
                print(f"   ❌ Removed {removed} fixtures matching {home_pattern} vs {away_pattern}")
        
        # Remove fixtures with unrealistic timestamps (microseconds indicate synthetic data)
        cursor = db.connection.execute('''
            DELETE FROM fixtures 
            WHERE sport_id = ? 
            AND start_time LIKE '%.%'
            AND start_time NOT LIKE '%:00Z'
        ''', (sport_id,))
        
        synthetic_removed = cursor.rowcount
        if synthetic_removed > 0:
            fake_fixtures_removed += synthetic_removed
            print(f"   ❌ Removed {synthetic_removed} fixtures with synthetic timestamps")
        
        # Remove fixtures from leagues that shouldn't have these teams
        cursor = db.connection.execute('''
            DELETE FROM fixtures 
            WHERE sport_id = ? 
            AND league_id IN (
                SELECT l.id FROM leagues l 
                WHERE l.name LIKE '%Premier League%'
            )
            AND id IN (
                SELECT f.id FROM fixtures f
                JOIN teams h ON f.home_team_id = h.id
                JOIN teams a ON f.away_team_id = a.id
                WHERE (
                    h.name LIKE '%Valencia%' OR h.name LIKE '%Lyon%' OR h.name LIKE '%Metz%' OR
                    h.name LIKE '%PSV%' OR h.name LIKE '%Galatasaray%' OR h.name LIKE '%Las Palmas%' OR
                    a.name LIKE '%Valencia%' OR a.name LIKE '%Lyon%' OR a.name LIKE '%Metz%' OR
                    a.name LIKE '%PSV%' OR a.name LIKE '%Galatasaray%' OR a.name LIKE '%Las Palmas%'
                )
            )
        ''', (sport_id,))
        
        league_mismatch_removed = cursor.rowcount
        if league_mismatch_removed > 0:
            fake_fixtures_removed += league_mismatch_removed
            print(f"   ❌ Removed {league_mismatch_removed} fixtures with league mismatches")
        
        # Commit all deletions
        db.connection.commit()
        
        # Count remaining fixtures
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures WHERE sport_id = ?
        ''', (sport_id,))
        total_after = cursor.fetchone()[0]
        
        print(f"\n📊 CLEANUP SUMMARY:")
        print(f"   🗑️ Total fake fixtures removed: {fake_fixtures_removed}")
        print(f"   ✅ Real fixtures remaining: {total_after}")
        print(f"   📉 Reduction: {total_before - total_after} fixtures")
        
        # Show sample of remaining real fixtures
        now = datetime.now()
        future_7_days = now + timedelta(days=7)
        
        cursor = db.connection.execute('''
            SELECT h.name, a.name, f.start_time, l.name, f.status
            FROM fixtures f
            JOIN teams h ON f.home_team_id = h.id
            JOIN teams a ON f.away_team_id = a.id
            JOIN leagues l ON f.league_id = l.id
            WHERE f.sport_id = ?
            AND f.start_time BETWEEN ? AND ?
            AND f.status IN ('SCHEDULED', 'TIMED')
            ORDER BY f.start_time
            LIMIT 10
        ''', (sport_id, now.isoformat(), future_7_days.isoformat()))
        
        print(f"\n🎯 SAMPLE REAL UPCOMING FIXTURES (Next 7 days):")
        real_fixtures = cursor.fetchall()
        
        if real_fixtures:
            for fixture in real_fixtures:
                start_time = datetime.fromisoformat(fixture[2].replace('Z', '+00:00'))
                days_from_now = (start_time.replace(tzinfo=None) - now).days
                print(f"   ✅ {fixture[0]} vs {fixture[1]}")
                print(f"      📅 {fixture[2]} ({days_from_now} days)")
                print(f"      🏆 {fixture[3]} | {fixture[4]}")
        else:
            print("   ⚠️ No real upcoming fixtures found in next 7 days")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        db.close()

def main():
    """Main cleanup function."""
    print("🚀 SOCCER FIXTURE CLEANUP UTILITY")
    print("=" * 80)
    
    success = clean_fake_fixtures()
    
    if success:
        print(f"\n🎉 SUCCESS: Fake fixtures cleaned!")
        print("The dashboard should now show only real upcoming matches.")
    else:
        print(f"\n❌ FAILED: Cleanup encountered errors.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
