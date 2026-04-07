#!/usr/bin/env python3
"""
Create Basketball Sport in Production Database
This script ensures the basketball sport exists before running collectors.
"""

import sqlite3
import os

def create_basketball_sport():
    """Create basketball sport in production database"""
    db_path = 'data/stakebrain_production.db'
    
    if not os.path.exists(db_path):
        print(f"❌ Database not found: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if basketball sport already exists
        cursor.execute("SELECT id, name FROM sports WHERE id = 4 OR name = 'basketball'")
        result = cursor.fetchone()
        
        if result:
            print(f"✅ Basketball sport already exists: ID={result[0]}, Name={result[1]}")
            return True
        
        # Create basketball sport with explicit ID
        cursor.execute("INSERT INTO sports (id, name) VALUES (4, 'basketball')")
        conn.commit()
        
        print("✅ Basketball sport created successfully with ID=4")
        
        # Verify creation
        cursor.execute("SELECT id, name FROM sports WHERE id = 4")
        result = cursor.fetchone()
        print(f"✅ Verification: ID={result[0]}, Name={result[1]}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error creating basketball sport: {str(e)}")
        return False

if __name__ == "__main__":
    print("🏀 Creating Basketball Sport in Production Database")
    print("=" * 50)
    
    success = create_basketball_sport()
    
    if success:
        print("\n🎉 Basketball sport setup completed successfully!")
    else:
        print("\n💥 Basketball sport setup failed!")
