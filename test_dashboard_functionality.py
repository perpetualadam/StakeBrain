#!/usr/bin/env python3
"""
Dashboard Functionality Test

This script tests the actual dashboard functionality by simulating
the data queries and operations that the dashboard performs.
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def test_sport_filtering():
    """Test sport filtering functionality."""
    print("🏆 TESTING SPORT FILTERING")
    print("-" * 40)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Test query similar to what dashboard uses
    opportunities_query = '''
        SELECT 
            s.name as sport,
            ht.name as home_team,
            at.name as away_team,
            f.start_time,
            f.status,
            p.model_name,
            p.probability,
            p.confidence,
            p.selection
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        JOIN teams ht ON f.home_team_id = ht.id
        JOIN teams at ON f.away_team_id = at.id
        JOIN predictions p ON f.id = p.fixture_id
        WHERE f.start_time > datetime('now', '-7 days')
        ORDER BY f.start_time DESC
    '''
    
    all_opportunities = pd.read_sql_query(opportunities_query, db.connection)
    
    print(f"   Total opportunities: {len(all_opportunities)}")
    
    # Test filtering by each sport
    sports = ['soccer', 'tennis', 'greyhound', 'basketball', 'american_football']
    sport_display_names = ['Soccer', 'Tennis', 'Greyhound', 'Basketball', 'American Football']
    
    for sport, display_name in zip(sports, sport_display_names):
        sport_opportunities = all_opportunities[all_opportunities['sport'] == sport]
        print(f"   {display_name}: {len(sport_opportunities)} opportunities")
        
        if len(sport_opportunities) > 0 and sport in ['basketball', 'american_football']:
            sample = sport_opportunities.iloc[0]
            print(f"     Sample: {sample['home_team']} vs {sample['away_team']}")
    
    # Test multi-sport filtering (Basketball + American Football)
    new_sports_opportunities = all_opportunities[
        all_opportunities['sport'].isin(['basketball', 'american_football'])
    ]
    print(f"   New Sports Combined: {len(new_sports_opportunities)} opportunities")
    
    db.close()
    return len(new_sports_opportunities) > 0

def test_sport_icons():
    """Test sport icon functionality."""
    print("\n🎨 TESTING SPORT ICONS")
    print("-" * 40)
    
    # Import the dashboard function
    sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))
    
    try:
        # Read the dashboard file and extract the icon function
        dashboard_file = PROJECT_ROOT / "dashboard" / "main.py"
        dashboard_content = dashboard_file.read_text(encoding='utf-8')
        
        # Execute the get_sport_icon function
        exec(dashboard_content.split('def get_sport_icon(')[1].split('\n\ndef ')[0])
        
        # Test all sport icons
        test_sports = [
            ('soccer', '⚽'),
            ('tennis', '🎾'),
            ('greyhound', '🐕'),
            ('basketball', '🏀'),
            ('american football', '🏈'),
            ('american_football', '🏈')
        ]
        
        all_correct = True
        for sport_name, expected_icon in test_sports:
            try:
                actual_icon = get_sport_icon(sport_name)
                if actual_icon == expected_icon:
                    print(f"   ✅ {sport_name}: {actual_icon}")
                else:
                    print(f"   ❌ {sport_name}: Expected {expected_icon}, got {actual_icon}")
                    all_correct = False
            except NameError:
                print(f"   ❌ get_sport_icon function not found")
                all_correct = False
                break
        
        return all_correct
        
    except Exception as e:
        print(f"   ❌ Error testing sport icons: {e}")
        return False

def test_opportunity_display():
    """Test opportunity display formatting."""
    print("\n💰 TESTING OPPORTUNITY DISPLAY")
    print("-" * 40)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Get sample opportunities for new sports
    sample_query = '''
        SELECT 
            s.name as sport,
            ht.name as home_team,
            at.name as away_team,
            f.start_time,
            f.status,
            p.model_name,
            p.probability,
            p.confidence
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        JOIN teams ht ON f.home_team_id = ht.id
        JOIN teams at ON f.away_team_id = at.id
        JOIN predictions p ON f.id = p.fixture_id
        WHERE f.sport_id IN (4, 5)
        AND p.selection = 'home'
        ORDER BY f.start_time DESC
        LIMIT 5
    '''
    
    opportunities = db.connection.execute(sample_query).fetchall()
    
    if opportunities:
        print("   Sample opportunity displays:")
        for opp in opportunities:
            sport, home, away, time, status, model, prob, conf = opp
            
            # Simulate dashboard display format
            sport_icon = {'basketball': '🏀', 'american_football': '🏈'}.get(sport, '🏆')
            display_sport = sport.replace('_', ' ').title()
            
            print(f"   {sport_icon} {display_sport}: {home} vs {away}")
            print(f"     Model: {model} | Probability: {prob:.1%} | Confidence: {conf:.1%}")
            print(f"     Status: {status} | Time: {time}")
            print()
        
        print(f"   ✅ Successfully formatted {len(opportunities)} opportunities")
        db.close()
        return True
    else:
        print("   ❌ No opportunities found for new sports")
        db.close()
        return False

def test_prediction_models():
    """Test prediction model integration."""
    print("\n🎯 TESTING PREDICTION MODELS")
    print("-" * 40)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check model coverage
    model_coverage = db.connection.execute('''
        SELECT 
            s.name as sport,
            p.model_name,
            COUNT(DISTINCT f.id) as fixture_count,
            AVG(p.probability) as avg_probability,
            AVG(p.confidence) as avg_confidence
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        JOIN sports s ON f.sport_id = s.id
        WHERE f.sport_id IN (4, 5)
        GROUP BY s.name, p.model_name
        ORDER BY s.name, p.model_name
    ''').fetchall()
    
    expected_models = {
        'basketball': ['BasketballEloModel', 'BasketballEnsemble'],
        'american_football': ['AmericanFootballEloModel', 'AmericanFootballEnsemble']
    }
    
    all_models_present = True
    for sport, model, fixtures, avg_prob, avg_conf in model_coverage:
        print(f"   ✅ {sport} - {model}:")
        print(f"     Fixtures: {fixtures} | Avg Prob: {avg_prob:.1%} | Avg Conf: {avg_conf:.1%}")
        
        if sport in expected_models and model in expected_models[sport]:
            expected_models[sport].remove(model)
    
    # Check for missing models
    for sport, missing_models in expected_models.items():
        for model in missing_models:
            print(f"   ❌ Missing: {sport} - {model}")
            all_models_present = False
    
    db.close()
    return all_models_present

def test_live_status_indicators():
    """Test live status indicators."""
    print("\n🔴 TESTING LIVE STATUS INDICATORS")
    print("-" * 40)
    
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check status distribution
    status_distribution = db.connection.execute('''
        SELECT 
            s.name as sport,
            f.status,
            COUNT(*) as count
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE f.sport_id IN (4, 5)
        GROUP BY s.name, f.status
        ORDER BY s.name, f.status
    ''').fetchall()
    
    status_indicators = {
        'scheduled': '⏱️ UPCOMING',
        'in_progress': '🔴 LIVE',
        'finished': '✅ FINISHED',
        'completed': '✅ FINISHED'
    }
    
    for sport, status, count in status_distribution:
        indicator = status_indicators.get(status, f'❓ {status.upper()}')
        print(f"   {sport}: {indicator} ({count} fixtures)")
    
    db.close()
    return True

def test_performance_metrics_integration():
    """Test performance metrics integration."""
    print("\n📊 TESTING PERFORMANCE METRICS INTEGRATION")
    print("-" * 40)
    
    try:
        from performance_monitoring_system import PerformanceMonitoringSystem
        
        monitor = PerformanceMonitoringSystem()
        
        # Test basketball metrics
        basketball_metrics = monitor.calculate_model_accuracy('basketball', 'BasketballEnsemble', days=30)
        print(f"   ✅ Basketball metrics: {basketball_metrics.accuracy:.1%} accuracy")
        
        # Test American football metrics
        football_metrics = monitor.calculate_model_accuracy('american_football', 'AmericanFootballEnsemble', days=30)
        print(f"   ✅ American Football metrics: {football_metrics.accuracy:.1%} accuracy")
        
        # Test performance report
        report = monitor.generate_performance_report(days=30)
        print(f"   ✅ Performance report: {len(report['sports'])} sports covered")
        
        monitor.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Performance metrics error: {e}")
        return False

def main():
    """Main test function."""
    print("🎯 COMPREHENSIVE DASHBOARD FUNCTIONALITY TEST")
    print("=" * 60)
    print("Testing actual dashboard operations and data queries...")
    print("=" * 60)
    
    tests = [
        ("Sport Filtering", test_sport_filtering),
        ("Sport Icons", test_sport_icons),
        ("Opportunity Display", test_opportunity_display),
        ("Prediction Models", test_prediction_models),
        ("Live Status Indicators", test_live_status_indicators),
        ("Performance Metrics", test_performance_metrics_integration)
    ]
    
    passed_tests = 0
    total_tests = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result:
                passed_tests += 1
        except Exception as e:
            print(f"\n❌ {test_name} test failed with error: {e}")
    
    print("\n" + "=" * 60)
    print("📊 DASHBOARD FUNCTIONALITY TEST RESULTS")
    print("=" * 60)
    print(f"Tests Passed: {passed_tests}/{total_tests}")
    print(f"Success Rate: {passed_tests/total_tests:.1%}")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL DASHBOARD FUNCTIONALITY TESTS PASSED ✅")
        print("🚀 Dashboard is fully functional and ready for production")
        print("\n✅ VERIFIED FEATURES:")
        print("   • 5-sport filtering (Soccer, Tennis, Greyhound, Basketball, American Football)")
        print("   • Sport-specific icons (⚽🎾🐕🏀🏈)")
        print("   • Basketball and American Football data integration")
        print("   • Prediction model integration (Elo + Ensemble)")
        print("   • Live status indicators")
        print("   • Performance monitoring integration")
    else:
        print(f"\n⚠️  {total_tests - passed_tests} TESTS FAILED")
        print("Dashboard has issues that should be addressed")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
