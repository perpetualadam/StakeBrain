#!/usr/bin/env python3
"""
Test script for StakeBrain foundation.
Tests basic functionality of configuration, database, and core components.
"""

import sys
import logging
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB
from engine.value_detector import ValueDetector
from engine.stake_calculator import StakeCalculator
from engine.risk_manager import RiskManager


def test_configuration():
    """Test configuration loading."""
    print("Testing configuration...")
    
    try:
        config = load_config()
        print(f"✓ Configuration loaded successfully")
        print(f"  - Betting min_edge: {config['betting']['min_edge']}")
        print(f"  - Database type: {config['database']['type']}")
        print(f"  - Logging level: {config['logging']['level']}")
        return True
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False


def test_logging():
    """Test logging system."""
    print("\nTesting logging...")
    
    try:
        config = load_config()
        setup_logging(config)
        
        logger = logging.getLogger("test")
        logger.info("Test log message")
        logger.warning("Test warning message")
        
        print("✓ Logging system initialized successfully")
        return True
    except Exception as e:
        print(f"✗ Logging test failed: {e}")
        return False


def test_database():
    """Test database functionality."""
    print("\nTesting database...")
    
    try:
        # Use test database
        db = StakeBrainDB("data/test_stakebrain.db")
        
        # Test sport insertion
        sport_id = db.insert_sport("soccer")
        print(f"✓ Sport inserted with ID: {sport_id}")
        
        # Test league insertion
        league_id = db.insert_league(sport_id, "Premier League", "England")
        print(f"✓ League inserted with ID: {league_id}")
        
        # Test team insertion
        team1_id = db.insert_team("Arsenal", sport_id, league_id, "England")
        team2_id = db.insert_team("Chelsea", sport_id, league_id, "England")
        print(f"✓ Teams inserted with IDs: {team1_id}, {team2_id}")
        
        # Test fixture insertion
        from datetime import datetime, timedelta
        fixture_data = {
            'sport_id': sport_id,
            'league_id': league_id,
            'home_team_id': team1_id,
            'away_team_id': team2_id,
            'start_time': datetime.now() + timedelta(days=1),
            'status': 'scheduled'
        }
        fixture_id = db.insert_fixture(fixture_data)
        print(f"✓ Fixture inserted with ID: {fixture_id}")
        
        # Test odds insertion
        odds_data = {
            'fixture_id': fixture_id,
            'bookmaker': 'Test Bookmaker',
            'market_type': '1x2',
            'selection': 'home',
            'odds': 2.50
        }
        odds_id = db.insert_odds(odds_data)
        print(f"✓ Odds inserted with ID: {odds_id}")
        
        # Test data retrieval
        fixtures = db.get_fixtures(sport="soccer")
        print(f"✓ Retrieved {len(fixtures)} fixtures")
        
        odds = db.get_latest_odds(fixture_id)
        print(f"✓ Retrieved {len(odds)} odds records")
        
        # Test performance summary
        performance = db.get_performance_summary()
        print(f"✓ Performance summary: {performance}")
        
        db.close()
        print("✓ Database test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False


def test_value_detector():
    """Test value detection."""
    print("\nTesting value detector...")
    
    try:
        config = load_config()
        detector = ValueDetector(config)
        
        # Test edge calculation
        edge = detector.calculate_edge(0.6, 2.0)  # 60% prob, 2.0 odds
        print(f"✓ Edge calculation: {edge:.3f}")
        
        # Test value bet detection
        is_value = detector.is_value_bet(edge, 0.6, 2.0)
        print(f"✓ Value bet detection: {is_value}")
        
        # Test Kelly fraction
        kelly = detector.calculate_kelly_fraction(edge, 2.0)
        print(f"✓ Kelly fraction: {kelly:.3f}")
        
        print("✓ Value detector test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Value detector test failed: {e}")
        return False


def test_stake_calculator():
    """Test stake calculation."""
    print("\nTesting stake calculator...")
    
    try:
        config = load_config()
        calculator = StakeCalculator(config)
        
        # Test stake calculation
        stake = calculator.calculate_stake(0.2, 0.6, 2.0)  # 20% edge, 60% prob, 2.0 odds
        print(f"✓ Stake calculation: ${stake:.2f}")
        
        # Test bankroll update
        calculator.update_bankroll(1500.0)
        print(f"✓ Bankroll updated to: ${calculator.bankroll}")
        
        # Test stake summary
        summary = calculator.get_stake_summary()
        print(f"✓ Stake summary: {summary}")
        
        print("✓ Stake calculator test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Stake calculator test failed: {e}")
        return False


def test_risk_manager():
    """Test risk management."""
    print("\nTesting risk manager...")
    
    try:
        config = load_config()
        risk_manager = RiskManager(config)
        
        # Test bet approval
        fixture = {'id': 1, 'sport_name': 'soccer'}
        approved = risk_manager.approve_bet(fixture, 20.0, 2.5)
        print(f"✓ Bet approval: {approved}")
        
        # Test risk summary
        summary = risk_manager.get_risk_summary()
        print(f"✓ Risk summary: {summary}")
        
        # Test emergency stop check
        emergency = risk_manager.check_emergency_stop()
        print(f"✓ Emergency stop check: {emergency}")
        
        print("✓ Risk manager test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Risk manager test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🧠 StakeBrain Foundation Test Suite")
    print("=" * 50)
    
    tests = [
        test_configuration,
        test_logging,
        test_database,
        test_value_detector,
        test_stake_calculator,
        test_risk_manager
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} crashed: {e}")
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Foundation is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Check the output above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
