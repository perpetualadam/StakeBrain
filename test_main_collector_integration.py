#!/usr/bin/env python3
"""
Test script for main collector integration with new soccer data collectors.
"""

import sys
sys.path.append('.')

from data.collectors.main_collector import MainDataCollector

def test_main_collector_info():
    """Test main collector information and available collectors."""
    print('📋 TESTING MAIN COLLECTOR INTEGRATION')
    print('=' * 50)
    
    try:
        # Initialize main collector (without database access)
        collector = MainDataCollector('data/test_integration.db')
        
        # Get available collectors
        available = collector.get_available_collectors()
        print(f'✅ Available collectors: {available}')
        
        # Check if new collectors are included
        expected_collectors = ['soccer', 'tennis_atp', 'tennis_wta', 'football_api', 'fpl_elo']
        missing_collectors = [name for name in expected_collectors if name not in available]
        
        if missing_collectors:
            print(f'❌ Missing collectors: {missing_collectors}')
            return False
        else:
            print(f'✅ All expected collectors are available')
        
        # Get collector info
        info = collector.get_collector_info()
        print(f'\n📊 COLLECTOR INFORMATION:')
        
        for name, details in info.items():
            print(f'\n{name.upper()}:')
            for key, value in details.items():
                print(f'  {key}: {value}')
        
        return True
        
    except Exception as e:
        print(f'❌ Error testing main collector: {e}')
        return False

def test_collector_initialization():
    """Test that all collectors can be initialized properly."""
    print('\n🔧 TESTING COLLECTOR INITIALIZATION')
    print('=' * 50)
    
    try:
        collector = MainDataCollector('data/test_integration.db')
        
        # Check that all collectors were initialized
        available = collector.get_available_collectors()
        
        for collector_name in available:
            if collector_name in collector.collectors:
                print(f'✅ {collector_name}: Initialized successfully')
            else:
                print(f'❌ {collector_name}: Failed to initialize')
                return False
        
        return True
        
    except Exception as e:
        print(f'❌ Error testing collector initialization: {e}')
        return False

def test_new_collector_configs():
    """Test that new collector configurations are properly loaded."""
    print('\n⚙️ TESTING NEW COLLECTOR CONFIGURATIONS')
    print('=' * 50)
    
    try:
        from data.collectors.config import CollectorConfig
        
        # Check that new repositories are in config
        repos = CollectorConfig.get_enabled_repositories()
        
        expected_new_repos = ['football_api', 'fpl_elo']
        
        for repo_name in expected_new_repos:
            if repo_name in repos:
                repo_config = repos[repo_name]
                print(f'✅ {repo_name}:')
                print(f'  Name: {repo_config.name}')
                print(f'  License: {repo_config.license}')
                print(f'  Attribution: {repo_config.attribution}')
                print(f'  Enabled: {repo_config.enabled}')
            else:
                print(f'❌ {repo_name}: Not found in configuration')
                return False
        
        return True
        
    except Exception as e:
        print(f'❌ Error testing collector configurations: {e}')
        return False

def test_scheduler_integration():
    """Test that scheduler can use the new collectors."""
    print('\n📅 TESTING SCHEDULER INTEGRATION')
    print('=' * 50)
    
    try:
        from data.collectors.scheduler import DataCollectionScheduler
        
        # Initialize scheduler (without starting it)
        scheduler = DataCollectionScheduler('data/test_integration.db')
        
        # Check that scheduler has access to new collectors
        available = scheduler.collector.get_available_collectors()
        
        expected_collectors = ['football_api', 'fpl_elo']
        
        for collector_name in expected_collectors:
            if collector_name in available:
                print(f'✅ {collector_name}: Available in scheduler')
            else:
                print(f'❌ {collector_name}: Not available in scheduler')
                return False
        
        # Test that enhanced soccer collection method exists
        if hasattr(scheduler, 'run_enhanced_soccer_collection'):
            print(f'✅ Enhanced soccer collection method available')
        else:
            print(f'❌ Enhanced soccer collection method not found')
            return False
        
        return True
        
    except Exception as e:
        print(f'❌ Error testing scheduler integration: {e}')
        return False

def main():
    """Test all integration aspects."""
    print('=== TESTING MAIN COLLECTOR INTEGRATION WITH NEW COLLECTORS ===')
    print()
    
    results = []
    
    # Test individual aspects
    results.append(test_main_collector_info())
    results.append(test_collector_initialization())
    results.append(test_new_collector_configs())
    results.append(test_scheduler_integration())
    
    # Summary
    print('\n📋 INTEGRATION TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results)
    total = len(results)
    
    print(f'Tests passed: {passed}/{total}')
    
    if passed == total:
        print('✅ All integration tests passed!')
        print('✅ New collectors are properly integrated with StakeBrain infrastructure.')
        print('✅ Ready for production deployment.')
    else:
        print('❌ Some integration tests failed. Please review and fix issues.')
    
    print()
    print('✅ Integration testing completed')

if __name__ == "__main__":
    main()
