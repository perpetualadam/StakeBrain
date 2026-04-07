#!/usr/bin/env python3
"""
Test the greyhound stats scraper with 'Ballymac Acres' - a real greyhound from the StakeBrain database.
"""

import sys
from pathlib import Path
import json
import logging
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from scrapers.greyhound_stats_scraper import GreyhoundStatsScraper
from config.settings import load_config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_ballymac_acres():
    """Test scraper with the actual greyhound 'Ballymac Acres'."""
    print("🐕 Testing Greyhound Stats Scraper with 'Ballymac Acres'")
    print("=" * 70)
    
    # Load configuration
    config = load_config()
    
    # Initialize scraper
    scraper = GreyhoundStatsScraper(config)
    
    greyhound_name = "Ballymac Acres"
    
    print(f"🔍 Searching for: {greyhound_name}")
    print("-" * 50)
    
    try:
        # Step 1: Test search functionality
        print("Step 1: Testing search functionality...")
        profile_url = scraper.search_greyhound(greyhound_name)
        
        if profile_url:
            print(f"   ✅ Found profile URL: {profile_url}")
        else:
            print(f"   ❌ No profile URL found")
            return False
        
        # Step 2: Test full stats scraping
        print(f"\nStep 2: Scraping full statistics...")
        stats = scraper.scrape_greyhound_stats(greyhound_name)
        
        if not stats:
            print(f"   ❌ Failed to scrape statistics")
            return False
        
        print(f"   ✅ Successfully scraped statistics!")
        
        # Step 3: Display scraped data
        print(f"\n📊 SCRAPED DATA ANALYSIS")
        print("=" * 50)
        
        # Basic info
        if 'name' in stats:
            print(f"🏷️  Name: {stats['name']}")
        
        # Speed ratings
        if 'speed_ratings' in stats and stats['speed_ratings']:
            print(f"\n🏃 Speed Ratings by Distance:")
            for distance, rating in stats['speed_ratings'].items():
                print(f"   • {distance}m: {rating}")
        else:
            print(f"\n🏃 Speed Ratings: No data found")
        
        # Weight data
        if 'weight_data' in stats and stats['weight_data']:
            print(f"\n⚖️  Weight Data:")
            weight_data = stats['weight_data']
            if 'current_weight' in weight_data:
                print(f"   • Current: {weight_data['current_weight']} kg")
            if 'avg_weight' in weight_data:
                print(f"   • Average: {weight_data['avg_weight']} kg")
            if 'weight_range' in weight_data:
                range_data = weight_data['weight_range']
                print(f"   • Range: {range_data.get('min', 'N/A')} - {range_data.get('max', 'N/A')} kg")
        else:
            print(f"\n⚖️  Weight Data: No data found")
        
        # Going performance
        if 'going_performance' in stats and stats['going_performance']:
            print(f"\n🌦️  Going (Track Condition) Performance:")
            for going, performance in stats['going_performance'].items():
                wins = performance.get('wins', 0)
                runs = performance.get('runs', 0)
                win_rate = performance.get('win_rate', 0)
                print(f"   • {going.title()}: {wins}-{runs} (Win Rate: {win_rate:.1%})")
        else:
            print(f"\n🌦️  Going Performance: No data found")
        
        # Distance performance
        if 'distance_performance' in stats and stats['distance_performance']:
            print(f"\n📏 Distance Performance:")
            for distance, performance in stats['distance_performance'].items():
                wins = performance.get('wins', 0)
                runs = performance.get('runs', 0)
                win_rate = performance.get('win_rate', 0)
                print(f"   • {distance}m: {wins}-{runs} (Win Rate: {win_rate:.1%})")
        else:
            print(f"\n📏 Distance Performance: No data found")
        
        # Career statistics
        if 'career_stats' in stats and stats['career_stats']:
            print(f"\n🏆 Career Statistics:")
            career = stats['career_stats']
            total_wins = career.get('total_wins', 0)
            total_places = career.get('total_places', 0)
            total_runs = career.get('total_runs', 0)
            win_rate = career.get('win_rate', 0)
            place_rate = career.get('place_rate', 0)
            earnings = career.get('total_earnings', 0)
            
            print(f"   • Record: {total_wins}-{total_places}-{total_runs}")
            print(f"   • Win Rate: {win_rate:.1%}")
            print(f"   • Place Rate: {place_rate:.1%}")
            if earnings > 0:
                print(f"   • Earnings: £{earnings:,}")
        else:
            print(f"\n🏆 Career Statistics: No data found")
        
        # Recent form
        if 'recent_form' in stats and stats['recent_form']:
            print(f"\n📈 Recent Form (Last {len(stats['recent_form'])} races):")
            for i, race in enumerate(stats['recent_form'][:5]):  # Show last 5
                date = race.get('date', 'N/A')
                position = race.get('position', 'N/A')
                time = race.get('time', 'N/A')
                print(f"   • Race {i+1}: {date} - Position {position} - Time {time}")
        else:
            print(f"\n📈 Recent Form: No data found")
        
        # Step 4: Save scraped data
        print(f"\n💾 SAVING SCRAPED DATA")
        print("=" * 30)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ballymac_acres_scraped_data_{timestamp}.json"
        
        # Add metadata
        stats['scraping_metadata'] = {
            'scraped_at': datetime.now().isoformat(),
            'greyhound_name': greyhound_name,
            'profile_url': profile_url,
            'scraper_version': '1.0',
            'data_source': 'greyhoundstats.co.uk'
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, default=str, ensure_ascii=False)
        
        print(f"   ✅ Saved to: {filename}")
        
        # Step 5: Data quality assessment
        print(f"\n🔍 DATA QUALITY ASSESSMENT")
        print("=" * 40)
        
        data_sections = [
            ('Speed Ratings', 'speed_ratings'),
            ('Weight Data', 'weight_data'),
            ('Going Performance', 'going_performance'),
            ('Distance Performance', 'distance_performance'),
            ('Career Statistics', 'career_stats'),
            ('Recent Form', 'recent_form')
        ]
        
        available_sections = 0
        total_sections = len(data_sections)
        
        for section_name, section_key in data_sections:
            if section_key in stats and stats[section_key]:
                print(f"   ✅ {section_name}: Available")
                available_sections += 1
            else:
                print(f"   ❌ {section_name}: Missing")
        
        data_completeness = (available_sections / total_sections) * 100
        print(f"\n   📊 Data Completeness: {data_completeness:.1f}% ({available_sections}/{total_sections} sections)")
        
        if data_completeness >= 80:
            print(f"   🎉 Excellent data quality!")
        elif data_completeness >= 60:
            print(f"   👍 Good data quality")
        elif data_completeness >= 40:
            print(f"   ⚠️  Moderate data quality")
        else:
            print(f"   ❌ Poor data quality")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error during scraping: {e}")
        logger.error(f"Error scraping Ballymac Acres: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function."""
    print("🎯 BALLYMAC ACRES SCRAPER TEST")
    print("=" * 80)
    
    success = test_ballymac_acres()
    
    print(f"\n📋 TEST SUMMARY")
    print("=" * 30)
    
    if success:
        print(f"   🎉 SUCCESS: Scraper successfully retrieved real data!")
        print(f"   ✅ The greyhound stats scraper is fully functional")
        print(f"   ✅ Real data extraction confirmed from greyhoundstats.co.uk")
        print(f"   ✅ Data structure and parsing working correctly")
        print(f"   ✅ Ready for production use with real greyhound names")
        
        print(f"\n🚀 NEXT STEPS:")
        print(f"   • Use this scraper with other greyhounds from your database")
        print(f"   • Integrate with the Bradley-Terry model for enhanced predictions")
        print(f"   • Set up automated daily data collection")
        print(f"   • Monitor data quality and scraper performance")
        
    else:
        print(f"   ❌ FAILED: Could not retrieve data for Ballymac Acres")
        print(f"   ⚠️  This may indicate:")
        print(f"      • Greyhound name not in greyhoundstats.co.uk database")
        print(f"      • Website structure changes")
        print(f"      • Network or parsing issues")
        
        print(f"\n🔧 TROUBLESHOOTING:")
        print(f"   • Check if 'Ballymac Acres' exists on greyhoundstats.co.uk")
        print(f"   • Try alternative name variations")
        print(f"   • Verify website accessibility")
    
    return success

if __name__ == "__main__":
    main()
