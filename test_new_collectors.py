#!/usr/bin/env python3
"""
Test script for new soccer data collectors.
"""

import sys
sys.path.append('.')

from data.database import StakeBrainDB
from data.collectors.football_api_collector import FootballAPICollector
from data.collectors.fpl_elo_collector import FPLEloCollector
from config.settings import load_config

def test_football_api_collector():
    """Test the Football API collector."""
    print('🏈 TESTING FOOTBALL API COLLECTOR')
    print('=' * 50)
    
    try:
        collector = FootballAPICollector('data/stakebrain_production.db')
        
        # Test data collection
        print('Collecting data...')
        result = collector.collect_data()

        if result.get('success'):
            data = result.get('data', [])
            print(f'✅ Collected {len(data)} records')

            if data:
                # Show sample record
                sample = data[0]
            print('\n📋 Sample record:')
            print(f"Event: {sample['event_name']}")
            print(f"League ID: {sample['league_id']}")
            print(f"Team ID: {sample['home_team_id']}")
            print(f"Status: {sample['status']}")
            
            # Show metadata
            import json
            metadata = json.loads(sample['metadata'])
            print(f"Type: {metadata['type']}")
            print(f"Source: {metadata['source']}")
            if 'position' in metadata:
                print(f"Position: {metadata['position']}")
                print(f"Points: {metadata['points']}")
        
            # Test attribution
            attribution = collector.get_attribution_info()
            print(f'\n📄 Attribution: {attribution["source"]} ({attribution["license"]})')

            return True
        else:
            print(f'❌ Collection failed: {result.get("error", "Unknown error")}')
            return False
        
    except Exception as e:
        print(f'❌ Error testing Football API collector: {e}')
        return False

def test_fpl_elo_collector():
    """Test the FPL Elo collector."""
    print('\n⚽ TESTING FPL ELO COLLECTOR')
    print('=' * 50)
    
    try:
        collector = FPLEloCollector('data/stakebrain_production.db')
        
        # Test data collection
        print('Collecting data...')
        result = collector.collect_data()

        if result.get('success'):
            data = result.get('data', [])
            print(f'✅ Collected {len(data)} records')

            if data:
                # Show sample records by type
                types_found = {}
                for record in data:
                    import json
                    metadata = json.loads(record['metadata'])
                    record_type = metadata['type']
                    if record_type not in types_found:
                        types_found[record_type] = record
            
            print(f'\n📋 Record types found: {list(types_found.keys())}')
            
            for record_type, sample in types_found.items():
                print(f'\n{record_type.upper()} sample:')
                print(f"Event: {sample['event_name']}")
                print(f"Player: {sample.get('player1_name', 'N/A')}")
                
                metadata = json.loads(sample['metadata'])
                if record_type == 'fpl_team_stats':
                    print(f"Elo Rating: {metadata.get('elo_rating', 'N/A')}")
                    print(f"Strength: {metadata.get('strength', 'N/A')}")
                elif record_type == 'fpl_player_stats':
                    print(f"Position: {metadata.get('position', 'N/A')}")
                    print(f"Total Points: {metadata.get('total_points', 'N/A')}")
        
            # Test attribution
            attribution = collector.get_attribution_info()
            print(f'\n📄 Attribution: {attribution["source"]} ({attribution["license"]})')
            print(f'Attribution Required: {attribution["attribution_required"]}')

            return True
        else:
            print(f'❌ Collection failed: {result.get("error", "Unknown error")}')
            return False
        
    except Exception as e:
        print(f'❌ Error testing FPL Elo collector: {e}')
        return False

def test_database_integration():
    """Test database integration with new collectors."""
    print('\n💾 TESTING DATABASE INTEGRATION')
    print('=' * 50)
    
    try:
        db = StakeBrainDB('data/stakebrain_production.db')

        # Test Football API collector
        print('Testing Football API database integration...')
        football_collector = FootballAPICollector('data/stakebrain_production.db')
        football_result = football_collector.collect_data()

        if football_result.get('success'):
            football_data = football_result.get('data', [])[:5]  # Test with first 5 records
            if football_data:
                # Note: The base collector should handle insertion automatically
                print(f'✅ Football API: Collected {len(football_data)} records for testing')
            else:
                print('⚠️ Football API: No data collected')
        else:
            print(f'❌ Football API: Collection failed - {football_result.get("error", "Unknown error")}')
        
        # Test FPL Elo collector
        print('Testing FPL Elo database integration...')
        fpl_collector = FPLEloCollector('data/stakebrain_production.db')
        fpl_result = fpl_collector.collect_data()

        if fpl_result.get('success'):
            fpl_data = fpl_result.get('data', [])[:10]  # Test with first 10 records
            if fpl_data:
                print(f'✅ FPL Elo: Collected {len(fpl_data)} records for testing')
            else:
                print('⚠️ FPL Elo: No data collected')
        else:
            print(f'❌ FPL Elo: Collection failed - {fpl_result.get("error", "Unknown error")}')
        
        # Check database state
        cursor = db.connection.cursor()
        
        # Count new fixtures
        cursor.execute("""
            SELECT COUNT(*) FROM fixtures 
            WHERE metadata LIKE '%football-api%' OR metadata LIKE '%FPL-Elo-Insights%'
        """)
        new_fixtures = cursor.fetchone()[0]
        print(f'📊 Total new fixtures in database: {new_fixtures}')
        
        # Count new teams
        cursor.execute("SELECT COUNT(*) FROM teams WHERE sport_id = 2")
        soccer_teams = cursor.fetchone()[0]
        print(f'📊 Total soccer teams in database: {soccer_teams}')
        
        # Count new leagues
        cursor.execute("SELECT COUNT(*) FROM leagues WHERE sport_id = 2")
        soccer_leagues = cursor.fetchone()[0]
        print(f'📊 Total soccer leagues in database: {soccer_leagues}')
        
        db.close()
        return True
        
    except Exception as e:
        print(f'❌ Error testing database integration: {e}')
        return False

def main():
    """Test all new collectors."""
    print('=== TESTING NEW SOCCER DATA COLLECTORS ===')
    print()
    
    results = []
    
    # Test individual collectors
    results.append(test_football_api_collector())
    results.append(test_fpl_elo_collector())
    results.append(test_database_integration())
    
    # Summary
    print('\n📋 TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results)
    total = len(results)
    
    print(f'Tests passed: {passed}/{total}')
    
    if passed == total:
        print('✅ All tests passed! New collectors are ready for production.')
    else:
        print('❌ Some tests failed. Please review and fix issues.')
    
    print()
    print('✅ New collector testing completed')

if __name__ == "__main__":
    main()
