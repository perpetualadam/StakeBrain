#!/usr/bin/env python3
"""
Test the greyhound scraper with a known real greyhound name.
"""

import sys
from pathlib import Path
import logging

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

def test_with_real_greyhound():
    """Test with a known real greyhound."""
    print("🐕 Testing with Real Greyhound Names")
    print("=" * 50)
    
    # Load configuration
    config = load_config()
    
    # Initialize scraper
    scraper = GreyhoundStatsScraper(config)
    
    # Test with known greyhounds from 2024
    test_greyhounds = [
        "Wicky Ned",  # 2024 Greyhound of the Year
        "Druids Say Go",  # Recent winner
        "Transfusion",  # Local winner mentioned
        "Ballymac Best",  # Common Ballymac prefix
        "Droopys Jet"  # Common Droopys prefix
    ]
    
    for greyhound_name in test_greyhounds:
        print(f"\n🔍 Testing with: {greyhound_name}")
        
        try:
            # Test search functionality
            profile_url = scraper.search_greyhound(greyhound_name)
            
            if profile_url:
                print(f"   ✅ Found profile URL: {profile_url}")
                
                # Test full stats scraping
                stats = scraper.scrape_greyhound_stats(greyhound_name)
                
                if stats:
                    print(f"   ✅ Successfully scraped stats!")
                    print(f"   📊 Data summary:")
                    
                    if 'speed_ratings' in stats and stats['speed_ratings']:
                        print(f"      • Speed ratings: {len(stats['speed_ratings'])} distances")
                    
                    if 'weight_data' in stats and stats['weight_data']:
                        print(f"      • Weight data: Available")
                    
                    if 'going_performance' in stats and stats['going_performance']:
                        print(f"      • Going performance: {len(stats['going_performance'])} conditions")
                    
                    if 'career_stats' in stats and stats['career_stats']:
                        career = stats['career_stats']
                        if 'total_runs' in career:
                            print(f"      • Career: {career.get('total_wins', 0)}-{career.get('total_places', 0)}-{career['total_runs']}")
                    
                    # This is a successful scrape - save it and exit
                    import json
                    filename = f"successful_scrape_{greyhound_name.replace(' ', '_').lower()}.json"
                    with open(filename, 'w') as f:
                        json.dump(stats, f, indent=2, default=str)
                    print(f"   💾 Saved successful scrape to: {filename}")
                    
                    return True
                else:
                    print(f"   ❌ Failed to scrape stats from profile")
            else:
                print(f"   ❌ No profile found")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
            logger.error(f"Error testing {greyhound_name}: {e}")
        
        # Rate limiting
        import time
        time.sleep(3)
    
    print(f"\n📊 No successful scrapes found")
    return False

if __name__ == "__main__":
    success = test_with_real_greyhound()
    if success:
        print("\n🎉 Successfully scraped real data from greyhoundstats.co.uk!")
    else:
        print("\n⚠️ No real data scraped - may need to investigate website structure further")
