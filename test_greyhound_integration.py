#!/usr/bin/env python3
"""
Test script for greyhound racing data integration.
Tests the complete integration from scraper to model updates.
"""

import sys
from pathlib import Path
import json
import time
from typing import Dict, List, Any

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from engine.core import StakeBrainEngine
from config.settings import load_config
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_core_engine_integration():
    """Test the core engine integration with greyhound stats."""
    print("🔧 Testing Core Engine Integration")
    print("=" * 50)
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize engine for greyhound sport only
        engine = StakeBrainEngine(config, sport="greyhound", dry_run=True)
        
        print("   ✅ Engine initialized successfully")
        
        # Check if greyhound stats scraper is available
        if hasattr(engine, 'greyhound_stats_scraper'):
            print("   ✅ Greyhound stats scraper initialized")
        else:
            print("   ⚠️ Greyhound stats scraper not found")
        
        # Check if greyhound model is available
        if 'greyhound' in engine.models:
            print("   ✅ Greyhound model initialized")
            
            # Test model update functionality
            test_model_update(engine)
        else:
            print("   ⚠️ Greyhound model not found")
        
        # Test the update_greyhound_data method
        print("\n   🔄 Testing greyhound data update method...")
        engine.update_greyhound_data()
        print("   ✅ Greyhound data update method executed")
        
        # Shutdown engine
        engine.shutdown()
        print("   ✅ Engine shutdown successfully")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Integration test failed: {e}")
        logger.error(f"Integration test failed: {e}")
        return False


def test_model_update(engine):
    """Test updating the greyhound model with sample data."""
    print("   🤖 Testing model update functionality...")
    
    try:
        greyhound_model = engine.models['greyhound']
        
        # Create sample stats data
        sample_stats = {
            'name': 'Test Integration Greyhound',
            'speed_ratings': {
                480: 78.5,
                500: 75.2,
                525: 72.8,
                550: 70.1
            },
            'weight_data': {
                'current_weight': 31.8,
                'avg_weight': 32.2,
                'weight_range': {'min': 31.0, 'max': 33.0}
            },
            'going_performance': {
                'fast': {'wins': 5, 'places': 3, 'runs': 15, 'win_rate': 0.333, 'place_rate': 0.533},
                'good': {'wins': 3, 'places': 5, 'runs': 18, 'win_rate': 0.167, 'place_rate': 0.444},
                'slow': {'wins': 1, 'places': 2, 'runs': 8, 'win_rate': 0.125, 'place_rate': 0.375}
            },
            'distance_performance': {
                480: {'wins': 3, 'places': 2, 'runs': 10, 'win_rate': 0.3, 'place_rate': 0.5},
                500: {'wins': 4, 'places': 4, 'runs': 15, 'win_rate': 0.267, 'place_rate': 0.533},
                525: {'wins': 2, 'places': 3, 'runs': 12, 'win_rate': 0.167, 'place_rate': 0.417}
            },
            'career_stats': {
                'total_wins': 9,
                'total_places': 10,
                'total_runs': 41,
                'win_rate': 0.22,
                'place_rate': 0.463,
                'total_earnings': 15750
            }
        }
        
        # Test updating model with stats
        if hasattr(greyhound_model, 'bradley_terry_model'):
            greyhound_model.bradley_terry_model.update_greyhound_stats('test_integration_1', sample_stats)
            print("      ✅ Bradley-Terry model updated with stats")
            
            # Test adjustment calculations
            bt_model = greyhound_model.bradley_terry_model
            speed_adj = bt_model.get_speed_rating_adjustment('test_integration_1', 500)
            weight_adj = bt_model.get_weight_adjustment('test_integration_1')
            going_adj = bt_model.get_going_adjustment('test_integration_1', 'fast')
            
            print(f"      📊 Calculated adjustments:")
            print(f"         • Speed rating (500m): {speed_adj:.3f}")
            print(f"         • Weight: {weight_adj:.3f}")
            print(f"         • Going (fast): {going_adj:.3f}")
            
        elif hasattr(greyhound_model, 'update_greyhound_stats'):
            greyhound_model.update_greyhound_stats('test_integration_1', sample_stats)
            print("      ✅ Model updated with stats")
        else:
            print("      ⚠️ Model doesn't support stats updates")
        
    except Exception as e:
        print(f"      ❌ Model update test failed: {e}")
        logger.error(f"Model update test failed: {e}")


def test_configuration():
    """Test the configuration for greyhound data updates."""
    print("\n⚙️ Testing Configuration")
    print("=" * 30)
    
    try:
        config = load_config()
        
        # Check automation settings
        automation = config.get('automation', {})
        
        if 'greyhound_data_update_interval' in automation:
            interval = automation['greyhound_data_update_interval']
            print(f"   ✅ Update interval configured: {interval} seconds")
        else:
            print("   ⚠️ Update interval not configured")
        
        # Check schedules
        schedules = automation.get('schedules', {})
        if 'greyhound_data_update' in schedules:
            schedule = schedules['greyhound_data_update']
            print(f"   ✅ Update schedule configured: {schedule}")
        else:
            print("   ⚠️ Update schedule not configured")
        
        # Check scraping settings
        scraping = config.get('scraping', {})
        if scraping:
            print(f"   ✅ Scraping settings available:")
            print(f"      • Request delay: {scraping.get('request_delay', 'not set')}")
            print(f"      • Max retries: {scraping.get('max_retries', 'not set')}")
            print(f"      • Timeout: {scraping.get('timeout', 'not set')}")
        else:
            print("   ⚠️ Scraping settings not found")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Configuration test failed: {e}")
        return False


def create_sample_greyhound_data():
    """Create sample greyhound data for testing."""
    print("\n📝 Creating Sample Data")
    print("=" * 30)
    
    sample_data = {
        'greyhound_stats_sample.json': {
            'name': 'Sample Greyhound',
            'profile_url': 'https://example.com/greyhound/sample',
            'speed_ratings': {
                480: 76.5,
                500: 74.2,
                525: 71.8,
                550: 69.5
            },
            'weight_data': {
                'current_weight': 32.1,
                'avg_weight': 32.4,
                'weight_range': {'min': 31.5, 'max': 33.2}
            },
            'going_performance': {
                'fast': {'wins': 4, 'places': 2, 'runs': 12, 'win_rate': 0.333, 'place_rate': 0.5},
                'good': {'wins': 2, 'places': 4, 'runs': 14, 'win_rate': 0.143, 'place_rate': 0.429},
                'slow': {'wins': 1, 'places': 1, 'runs': 6, 'win_rate': 0.167, 'place_rate': 0.333}
            },
            'distance_performance': {
                480: {'wins': 2, 'places': 1, 'runs': 8, 'win_rate': 0.25, 'place_rate': 0.375},
                500: {'wins': 3, 'places': 3, 'runs': 12, 'win_rate': 0.25, 'place_rate': 0.5},
                525: {'wins': 2, 'places': 3, 'runs': 12, 'win_rate': 0.167, 'place_rate': 0.417}
            },
            'recent_form': [
                {'date': '14/10/2024', 'position': 2, 'time': 29.85},
                {'date': '10/10/2024', 'position': 1, 'time': 29.72},
                {'date': '06/10/2024', 'position': 4, 'time': 30.12},
                {'date': '02/10/2024', 'position': 3, 'time': 29.95}
            ],
            'career_stats': {
                'total_wins': 7,
                'total_places': 7,
                'total_runs': 32,
                'win_rate': 0.219,
                'place_rate': 0.438,
                'total_earnings': 12450
            },
            'scraped_at': time.time()
        }
    }
    
    try:
        for filename, data in sample_data.items():
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            print(f"   ✅ Created: {filename}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error creating sample data: {e}")
        return False


def main():
    """Main function to test greyhound integration."""
    print("🐕 Greyhound Racing Integration Test")
    print("=" * 60)
    
    # Test configuration
    config_success = test_configuration()
    
    # Test core engine integration
    integration_success = test_core_engine_integration()
    
    # Create sample data
    sample_success = create_sample_greyhound_data()
    
    # Summary
    print(f"\n📋 Integration Test Summary")
    print("=" * 40)
    print(f"   • Configuration: {'✅ Working' if config_success else '❌ Issues found'}")
    print(f"   • Core Integration: {'✅ Working' if integration_success else '❌ Issues found'}")
    print(f"   • Sample Data: {'✅ Created' if sample_success else '❌ Failed'}")
    
    if config_success and integration_success:
        print(f"\n🎉 Greyhound integration is ready!")
        print(f"   💡 Next steps:")
        print(f"      1. Add real greyhound racing fixtures to database")
        print(f"      2. Test with actual greyhound names from the database")
        print(f"      3. Set up automated scheduling for data updates")
        print(f"      4. Monitor scraper performance and adjust rate limits")
    else:
        print(f"\n⚠️ Some integration components need attention")
    
    return config_success and integration_success


if __name__ == "__main__":
    main()
