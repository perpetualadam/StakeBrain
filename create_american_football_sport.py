#!/usr/bin/env python3
"""
Create American Football Sport in StakeBrain Database
Creates the american_football sport entry with sport_id=5 in the production database.
"""

import sqlite3
import sys
from datetime import datetime

def create_american_football_sport():
    """Create american football sport in production database"""
    db_path = 'data/stakebrain_production.db'
    
    try:
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if american football sport already exists
        cursor.execute("SELECT id, name FROM sports WHERE id = 5 OR name = 'american_football'")
        existing = cursor.fetchone()
        
        if existing:
            print(f"✅ American football sport already exists: ID={existing[0]}, Name='{existing[1]}'")
            return True
        
        # Create american football sport with explicit ID
        cursor.execute("""
            INSERT INTO sports (id, name, created_at) 
            VALUES (5, 'american_football', ?)
        """, (datetime.now().isoformat(),))
        
        conn.commit()
        print("✅ American football sport created successfully with ID=5")
        
        # Verify creation
        cursor.execute("SELECT id, name, created_at FROM sports WHERE id = 5")
        result = cursor.fetchone()
        if result:
            print(f"📊 Verification: ID={result[0]}, Name='{result[1]}, Created={result[2]}'")
        
        return True
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    finally:
        if conn:
            conn.close()

def main():
    """Main function"""
    print("🏈 Creating American Football Sport in StakeBrain Database")
    print("=" * 60)
    
    success = create_american_football_sport()
    
    if success:
        print("\n✅ American football sport setup completed successfully!")
        print("🏈 Ready for NFL data collection")
    else:
        print("\n❌ Failed to create american football sport")
        sys.exit(1)

if __name__ == "__main__":
    main()
