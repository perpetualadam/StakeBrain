#!/usr/bin/env python3
"""
Database migration to add greyhound statistics tables.
This migration adds tables to store scraped greyhound statistics from greyhoundstats.co.uk.
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
import sys

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

logger = logging.getLogger(__name__)

def create_greyhound_stats_tables(db_connection):
    """Create tables for storing greyhound statistics."""
    
    # 1. Greyhound Statistics Summary Table
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_stats (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            profile_url TEXT,
            total_runs INTEGER DEFAULT 0,
            total_wins INTEGER DEFAULT 0,
            total_places INTEGER DEFAULT 0,
            win_rate REAL DEFAULT 0.0,
            place_rate REAL DEFAULT 0.0,
            total_earnings INTEGER DEFAULT 0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            data_quality_score REAL DEFAULT 0.0,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            UNIQUE(team_id)
        )
    """)
    
    # 2. Speed Ratings by Distance
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_speed_ratings (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            distance_meters INTEGER NOT NULL,
            speed_rating REAL NOT NULL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            UNIQUE(team_id, distance_meters)
        )
    """)
    
    # 3. Weight Data
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_weight_data (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            current_weight REAL,
            average_weight REAL,
            min_weight REAL,
            max_weight REAL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            UNIQUE(team_id)
        )
    """)
    
    # 4. Going (Track Condition) Performance
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_going_performance (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            going_condition TEXT NOT NULL,  -- fast, good, slow, heavy
            wins INTEGER DEFAULT 0,
            places INTEGER DEFAULT 0,
            runs INTEGER DEFAULT 0,
            win_rate REAL DEFAULT 0.0,
            place_rate REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            UNIQUE(team_id, going_condition)
        )
    """)
    
    # 5. Distance Performance
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_distance_performance (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            distance_meters INTEGER NOT NULL,
            wins INTEGER DEFAULT 0,
            places INTEGER DEFAULT 0,
            runs INTEGER DEFAULT 0,
            win_rate REAL DEFAULT 0.0,
            place_rate REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            UNIQUE(team_id, distance_meters)
        )
    """)
    
    # 6. Recent Form (Race History)
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_recent_form (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            race_date TEXT NOT NULL,
            track_name TEXT,
            trap_number TEXT,
            grade TEXT,
            distance_meters TEXT,
            starting_price TEXT,
            finish_position TEXT,
            sectional_time TEXT,
            actual_time TEXT,
            going_condition TEXT,
            calculated_time TEXT,
            rating TEXT,
            trainer TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (team_id) REFERENCES teams (id)
        )
    """)
    
    # 7. Data Quality Tracking
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS greyhound_data_quality (
            id INTEGER PRIMARY KEY,
            team_id INTEGER NOT NULL,
            scraping_attempt_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN DEFAULT FALSE,
            error_message TEXT,
            data_sections_found INTEGER DEFAULT 0,
            total_data_sections INTEGER DEFAULT 6,
            quality_score REAL DEFAULT 0.0,
            FOREIGN KEY (team_id) REFERENCES teams (id)
        )
    """)
    
    # Create indexes for performance
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_greyhound_stats_team_id ON greyhound_stats(team_id)",
        "CREATE INDEX IF NOT EXISTS idx_greyhound_stats_last_updated ON greyhound_stats(last_updated)",
        "CREATE INDEX IF NOT EXISTS idx_speed_ratings_team_distance ON greyhound_speed_ratings(team_id, distance_meters)",
        "CREATE INDEX IF NOT EXISTS idx_going_performance_team_condition ON greyhound_going_performance(team_id, going_condition)",
        "CREATE INDEX IF NOT EXISTS idx_distance_performance_team_distance ON greyhound_distance_performance(team_id, distance_meters)",
        "CREATE INDEX IF NOT EXISTS idx_recent_form_team_date ON greyhound_recent_form(team_id, race_date)",
        "CREATE INDEX IF NOT EXISTS idx_data_quality_team_id ON greyhound_data_quality(team_id)"
    ]
    
    for index_sql in indexes:
        db_connection.execute(index_sql)
    
    logger.info("Created greyhound statistics tables and indexes")

def run_migration():
    """Run the migration to add greyhound statistics tables."""
    print("🗄️ Running Greyhound Statistics Database Migration")
    print("=" * 60)
    
    try:
        # Connect to database
        db = StakeBrainDB('data/stakebrain_production.db')
        
        print("📊 Creating greyhound statistics tables...")
        create_greyhound_stats_tables(db.connection)
        
        # Commit changes
        db.connection.commit()
        
        print("✅ Migration completed successfully!")
        print("\n📋 Created Tables:")
        print("   • greyhound_stats - Summary statistics")
        print("   • greyhound_speed_ratings - Speed ratings by distance")
        print("   • greyhound_weight_data - Weight information")
        print("   • greyhound_going_performance - Track condition performance")
        print("   • greyhound_distance_performance - Distance-specific performance")
        print("   • greyhound_recent_form - Recent race history")
        print("   • greyhound_data_quality - Data quality tracking")
        
        # Verify tables were created
        cursor = db.connection.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name LIKE 'greyhound_%'
            ORDER BY name
        """)
        
        tables = cursor.fetchall()
        print(f"\n✅ Verified {len(tables)} greyhound tables created:")
        for table in tables:
            print(f"   • {table[0]}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        logger.error(f"Migration failed: {e}")
        return False

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    success = run_migration()
    if success:
        print("\n🎉 Greyhound statistics database migration completed!")
    else:
        print("\n❌ Migration failed - check logs for details")
        sys.exit(1)
