#!/usr/bin/env python3
"""
Greyhound Data Collection Script for StakeBrain.
Tests the greyhound stats scraper and updates model data.
"""

import sys
from pathlib import Path
import json
import time
from typing import Dict, List, Any

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from scrapers.greyhound_stats_scraper import GreyhoundStatsScraper
from models.greyhound.bradley_terry_model import GreyhoundBradleyTerryModel
from data.database import StakeBrainDB
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """Load configuration from YAML file."""
    try:
        import yaml
        with open('config/config.yaml', 'r') as f:
            return yaml.safe_load(f)
    except Exception as e:
        logger.warning(f"Could not load config: {e}")
        return {
            'scraping': {
                'request_delay': 2.0,
                'max_retries': 3,
                'timeout': 30,
                'user_agents_rotation': True
            }
        }


def test_greyhound_scraper():
    """Test the greyhound stats scraper with sample data."""
    print("🐕 Testing Greyhound Stats Scraper")
    print("=" * 50)
    
    # Load configuration
    config = load_config()
    
    # Initialize scraper
    scraper = GreyhoundStatsScraper(config)
    
    # Test greyhounds - these are common names that might exist
    test_greyhounds = [
        "Ballymac Matt",
        "Swift Volt",
        "Droopys Sydney",
        "Kinloch Brae",
        "Droopys Verve"
    ]
    
    successful_scrapes = 0
    
    for greyhound_name in test_greyhounds:
        print(f"\n🔍 Testing scraper with: {greyhound_name}")
        
        try:
            # Test search functionality
            profile_url = scraper.search_greyhound(greyhound_name)
            
            if profile_url:
                print(f"   ✅ Found profile URL: {profile_url}")
                
                # Test full stats scraping
                stats = scraper.scrape_greyhound_stats(greyhound_name)
                
                if stats:
                    print(f"   ✅ Successfully scraped stats")
                    display_greyhound_stats(stats)
                    successful_scrapes += 1
                    
                    # Save sample data for inspection
                    save_sample_data(greyhound_name, stats)
                    
                    # Only test one successful scrape to avoid overloading the site
                    break
                else:
                    print(f"   ❌ Failed to scrape stats")
            else:
                print(f"   ❌ Greyhound not found")
                
        except Exception as e:
            print(f"   ❌ Error testing {greyhound_name}: {e}")
            logger.error(f"Error testing {greyhound_name}: {e}")
        
        # Rate limiting between tests
        time.sleep(3)
    
    print(f"\n📊 Test Results:")
    print(f"   • Successful scrapes: {successful_scrapes}/{len(test_greyhounds)}")
    
    if successful_scrapes > 0:
        print("   ✅ Scraper is working correctly!")
        return True
    else:
        print("   ❌ Scraper needs debugging")
        return False


def display_greyhound_stats(stats: Dict[str, Any]):
    """Display scraped greyhound statistics."""
    print(f"   📋 Greyhound Stats for {stats['name']}:")
    
    # Basic info
    if 'age' in stats:
        print(f"      • Age: {stats['age']} years")
    if 'sex' in stats:
        print(f"      • Sex: {stats['sex']}")
    if 'trainer' in stats:
        print(f"      • Trainer: {stats['trainer']}")
    
    # Speed ratings
    speed_ratings = stats.get('speed_ratings', {})
    if speed_ratings:
        print(f"      • Speed Ratings:")
        for distance, rating in sorted(speed_ratings.items()):
            print(f"        - {distance}m: {rating}")
    
    # Weight data
    weight_data = stats.get('weight_data', {})
    if weight_data:
        print(f"      • Weight Data:")
        if 'current_weight' in weight_data:
            print(f"        - Current: {weight_data['current_weight']}kg")
        if 'avg_weight' in weight_data:
            print(f"        - Average: {weight_data['avg_weight']:.1f}kg")
    
    # Going performance
    going_performance = stats.get('going_performance', {})
    if going_performance:
        print(f"      • Going Performance:")
        for going, perf in going_performance.items():
            win_rate = perf.get('win_rate', 0) * 100
            print(f"        - {going.title()}: {perf['wins']}-{perf['places']}-{perf['runs']} ({win_rate:.1f}% win rate)")
    
    # Distance performance
    distance_performance = stats.get('distance_performance', {})
    if distance_performance:
        print(f"      • Distance Performance:")
        for distance, perf in sorted(distance_performance.items()):
            win_rate = perf.get('win_rate', 0) * 100
            print(f"        - {distance}m: {perf['wins']}-{perf['places']}-{perf['runs']} ({win_rate:.1f}% win rate)")
    
    # Career stats
    career_stats = stats.get('career_stats', {})
    if career_stats:
        print(f"      • Career Stats:")
        if 'total_runs' in career_stats:
            win_rate = career_stats.get('win_rate', 0) * 100
            print(f"        - Record: {career_stats.get('total_wins', 0)}-{career_stats.get('total_places', 0)}-{career_stats['total_runs']} ({win_rate:.1f}% win rate)")
        if 'total_earnings' in career_stats:
            print(f"        - Earnings: £{career_stats['total_earnings']:,}")
    
    # Recent form
    recent_form = stats.get('recent_form', [])
    if recent_form:
        print(f"      • Recent Form ({len(recent_form)} races):")
        for i, race in enumerate(recent_form[:5]):  # Show first 5
            race_info = []
            if 'date' in race:
                race_info.append(f"Date: {race['date']}")
            if 'position' in race:
                race_info.append(f"Pos: {race['position']}")
            if 'time' in race:
                race_info.append(f"Time: {race['time']}")
            
            if race_info:
                print(f"        - Race {i+1}: {', '.join(race_info)}")


def save_sample_data(greyhound_name: str, stats: Dict[str, Any]):
    """Save sample scraped data for inspection."""
    filename = f"sample_greyhound_data_{greyhound_name.replace(' ', '_').lower()}.json"
    
    try:
        with open(filename, 'w') as f:
            json.dump(stats, f, indent=2, default=str)
        print(f"   💾 Sample data saved to: {filename}")
    except Exception as e:
        logger.error(f"Error saving sample data: {e}")


def test_model_integration():
    """Test integration with Bradley-Terry model."""
    print(f"\n🤖 Testing Model Integration")
    print("=" * 40)
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize model
        model = GreyhoundBradleyTerryModel(config)
        
        # Create sample stats data
        sample_stats = {
            'name': 'Test Greyhound',
            'speed_ratings': {500: 75.5, 525: 72.3, 550: 70.1},
            'weight_data': {
                'current_weight': 32.5,
                'avg_weight': 32.8,
                'weight_range': {'min': 32.0, 'max': 33.5}
            },
            'going_performance': {
                'fast': {'wins': 3, 'places': 2, 'runs': 10, 'win_rate': 0.3, 'place_rate': 0.5},
                'good': {'wins': 2, 'places': 4, 'runs': 15, 'win_rate': 0.133, 'place_rate': 0.4}
            },
            'distance_performance': {
                500: {'wins': 4, 'places': 3, 'runs': 12, 'win_rate': 0.333, 'place_rate': 0.583},
                525: {'wins': 1, 'places': 3, 'runs': 8, 'win_rate': 0.125, 'place_rate': 0.5}
            }
        }
        
        # Test updating model with stats
        model.update_greyhound_stats('test_greyhound_1', sample_stats)
        print("   ✅ Successfully updated model with stats")
        
        # Test adjustment calculations
        speed_adj = model.get_speed_rating_adjustment('test_greyhound_1', 500)
        weight_adj = model.get_weight_adjustment('test_greyhound_1')
        going_adj = model.get_going_adjustment('test_greyhound_1', 'fast')
        
        print(f"   📊 Adjustment Factors:")
        print(f"      • Speed rating (500m): {speed_adj:.3f}")
        print(f"      • Weight: {weight_adj:.3f}")
        print(f"      • Going (fast): {going_adj:.3f}")
        
        # Test feature importance
        importance = model.get_feature_importance()
        print(f"   🎯 Feature Importance:")
        for feature, weight in importance.items():
            print(f"      • {feature}: {weight:.1%}")
        
        print("   ✅ Model integration working correctly!")
        return True
        
    except Exception as e:
        print(f"   ❌ Model integration error: {e}")
        logger.error(f"Model integration error: {e}")
        return False


def get_database_greyhounds() -> List[str]:
    """Get list of greyhounds from database for testing."""
    try:
        db = StakeBrainDB("data/stakebrain_production.db")
        
        # Get greyhounds from recent races (last 30 days)
        cursor = db.connection.execute("""
            SELECT DISTINCT t.name
            FROM teams t
            JOIN fixtures f ON (f.home_team_id = t.id OR f.away_team_id = t.id)
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'greyhound'
            AND f.start_time > datetime('now', '-30 days')
            LIMIT 10
        """)
        
        greyhounds = [row[0] for row in cursor.fetchall()]
        db.close()
        
        return greyhounds
        
    except Exception as e:
        logger.error(f"Error getting database greyhounds: {e}")
        return []


def main():
    """Main function to test greyhound data collection."""
    print("🐕 Greyhound Data Collection Test")
    print("=" * 60)
    
    # Test scraper functionality
    scraper_success = test_greyhound_scraper()
    
    # Test model integration
    model_success = test_model_integration()
    
    # Check for database greyhounds
    print(f"\n🗄️ Checking Database for Greyhounds")
    print("=" * 40)
    
    db_greyhounds = get_database_greyhounds()
    if db_greyhounds:
        print(f"   ✅ Found {len(db_greyhounds)} greyhounds in database:")
        for greyhound in db_greyhounds[:5]:  # Show first 5
            print(f"      • {greyhound}")
        if len(db_greyhounds) > 5:
            print(f"      ... and {len(db_greyhounds) - 5} more")
    else:
        print("   ⚠️ No greyhounds found in database")
        print("   💡 You may need to add greyhound racing data first")
    
    # Summary
    print(f"\n📋 Test Summary")
    print("=" * 30)
    print(f"   • Scraper: {'✅ Working' if scraper_success else '❌ Needs debugging'}")
    print(f"   • Model Integration: {'✅ Working' if model_success else '❌ Needs debugging'}")
    print(f"   • Database Greyhounds: {'✅ Available' if db_greyhounds else '⚠️ None found'}")
    
    if scraper_success and model_success:
        print(f"\n🎉 Greyhound data collection system is ready!")
        print(f"   💡 Next steps:")
        print(f"      1. Add greyhound racing fixtures to database")
        print(f"      2. Run regular data collection")
        print(f"      3. Integrate with core betting engine")
    else:
        print(f"\n⚠️ Some components need attention before full deployment")
    
    return scraper_success and model_success


if __name__ == "__main__":
    main()
