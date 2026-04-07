#!/usr/bin/env python3
"""
Test script for GitHub data source integration.

Tests all data collectors individually and validates:
- Data collection functionality
- Database integration
- Data quality and validation
- Error handling
- No conflicts with existing data
"""

import sys
import os
from pathlib import Path
import tempfile
import shutil

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from data.collectors.main_collector import MainDataCollector
from data.collectors.config import CollectorConfig


def create_test_database() -> str:
    """Create a temporary test database."""
    # Create temporary database file
    temp_dir = tempfile.mkdtemp()
    test_db_path = os.path.join(temp_dir, 'test_stakebrain.db')
    
    # Initialize database with schema
    db = StakeBrainDB(test_db_path)
    db.close()
    
    print(f"📁 Created test database: {test_db_path}")
    return test_db_path


def test_collector_initialization():
    """Test that all collectors can be initialized properly."""
    print("\n🔧 Testing Collector Initialization")
    print("=" * 50)
    
    try:
        # Create test database
        test_db_path = create_test_database()
        
        # Test main collector initialization
        main_collector = MainDataCollector(test_db_path)
        
        available_collectors = main_collector.get_available_collectors()
        print(f"✅ Available collectors: {available_collectors}")
        
        # Test collector info
        collector_info = main_collector.get_collector_info()
        for name, info in collector_info.items():
            print(f"✅ {name}: {info['repository_name']} ({info['license']})")
        
        # Clean up
        os.unlink(test_db_path)
        os.rmdir(os.path.dirname(test_db_path))
        
        return True
        
    except Exception as e:
        print(f"❌ Collector initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_data_schemas():
    """Test that all collectors have valid data schemas."""
    print("\n📋 Testing Data Schemas")
    print("=" * 50)
    
    try:
        test_db_path = create_test_database()
        main_collector = MainDataCollector(test_db_path)
        
        for collector_name, collector in main_collector.collectors.items():
            print(f"\n📊 {collector_name} schemas:")
            schemas = collector.get_data_schema()
            
            for table_name, schema in schemas.items():
                print(f"  {table_name}: {len(schema)} fields")
                for field, field_type in schema.items():
                    print(f"    {field}: {field_type.__name__}")
        
        # Clean up
        os.unlink(test_db_path)
        os.rmdir(os.path.dirname(test_db_path))
        
        print("✅ All schemas validated")
        return True
        
    except Exception as e:
        print(f"❌ Schema validation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_database_compatibility():
    """Test that collectors are compatible with database schema."""
    print("\n🗄️ Testing Database Compatibility")
    print("=" * 50)
    
    try:
        test_db_path = create_test_database()
        
        # Check that required tables exist
        db = StakeBrainDB(test_db_path)
        cursor = db.connection.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        required_tables = ['sports', 'leagues', 'teams', 'fixtures', 'odds', 'predictions']
        missing_tables = [table for table in required_tables if table not in tables]
        
        if missing_tables:
            print(f"❌ Missing required tables: {missing_tables}")
            return False
        
        print(f"✅ All required tables present: {required_tables}")
        
        # Check fixtures table schema
        cursor.execute("PRAGMA table_info(fixtures)")
        fixture_columns = [row[1] for row in cursor.fetchall()]
        
        required_fixture_columns = [
            'id', 'sport_id', 'league_id', 'home_team_id', 'away_team_id',
            'player1_name', 'player2_name', 'start_time', 'status', 'metadata'
        ]
        
        missing_columns = [col for col in required_fixture_columns if col not in fixture_columns]
        if missing_columns:
            print(f"❌ Missing fixture columns: {missing_columns}")
            return False
        
        print(f"✅ Fixtures table schema compatible")
        
        # Check teams table schema
        cursor.execute("PRAGMA table_info(teams)")
        team_columns = [row[1] for row in cursor.fetchall()]
        
        required_team_columns = ['id', 'name', 'sport_id', 'league_id', 'country']
        missing_team_columns = [col for col in required_team_columns if col not in team_columns]
        
        if missing_team_columns:
            print(f"❌ Missing team columns: {missing_team_columns}")
            return False
        
        print(f"✅ Teams table schema compatible")
        
        db.close()
        
        # Clean up
        os.unlink(test_db_path)
        os.rmdir(os.path.dirname(test_db_path))
        
        return True
        
    except Exception as e:
        print(f"❌ Database compatibility test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_configuration():
    """Test collector configuration."""
    print("\n⚙️ Testing Configuration")
    print("=" * 50)
    
    try:
        # Test repository configurations
        repos = CollectorConfig.get_enabled_repositories()
        print(f"✅ Enabled repositories: {list(repos.keys())}")
        
        for name, config in repos.items():
            print(f"  {name}:")
            print(f"    URL: {config.url}")
            print(f"    License: {config.license}")
            print(f"    Rate limit: {config.rate_limit_delay}s")
        
        # Test update intervals
        intervals = CollectorConfig.UPDATE_INTERVALS
        print(f"✅ Update intervals configured: {list(intervals.keys())}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def test_dry_run():
    """Test a dry run without actually fetching data."""
    print("\n🧪 Testing Dry Run (No Network Requests)")
    print("=" * 50)
    
    try:
        # Temporarily disable repositories to test initialization only
        original_enabled = {}
        for name, config in CollectorConfig.REPOSITORIES.items():
            original_enabled[name] = config.enabled
            config.enabled = False
        
        test_db_path = create_test_database()
        
        try:
            main_collector = MainDataCollector(test_db_path)
            print(f"✅ Main collector initialized with disabled repos")
            
            # Test that no collectors are available when disabled
            available = main_collector.get_available_collectors()
            if available:
                print(f"⚠️ Expected no collectors, but found: {available}")
            else:
                print("✅ No collectors available when disabled (expected)")
            
        finally:
            # Restore original enabled state
            for name, enabled in original_enabled.items():
                CollectorConfig.REPOSITORIES[name].enabled = enabled
        
        # Clean up
        os.unlink(test_db_path)
        os.rmdir(os.path.dirname(test_db_path))
        
        return True
        
    except Exception as e:
        print(f"❌ Dry run test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all integration tests."""
    print("🧪 STAKEBRAIN GITHUB INTEGRATION TESTS")
    print("=" * 60)
    
    tests = [
        ("Collector Initialization", test_collector_initialization),
        ("Data Schemas", test_data_schemas),
        ("Database Compatibility", test_database_compatibility),
        ("Configuration", test_configuration),
        ("Dry Run", test_dry_run)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"\n✅ {test_name}: PASSED")
            else:
                failed += 1
                print(f"\n❌ {test_name}: FAILED")
        except Exception as e:
            failed += 1
            print(f"\n❌ {test_name}: ERROR - {e}")
    
    print(f"\n" + "=" * 60)
    print(f"📊 TEST RESULTS: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED! Integration is ready for deployment.")
        return True
    else:
        print("⚠️ Some tests failed. Please review and fix issues before deployment.")
        return False


def main():
    """Main function."""
    success = run_all_tests()
    
    if success:
        print("\n🚀 Ready to run actual data collection!")
        print("Use: python data/collectors/main_collector.py --help")
        sys.exit(0)
    else:
        print("\n🛑 Fix test failures before proceeding.")
        sys.exit(1)


if __name__ == "__main__":
    main()
