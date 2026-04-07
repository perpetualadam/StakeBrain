#!/usr/bin/env python3
"""
Script to activate real data sources for StakeBrain.
Switches from demo data to live data collection.
"""

import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config, update_config
from data.database import StakeBrainDB
from scrapers.odds_scraper import OddsPortalScraper
from social_monitor.twitter_monitor import TwitterMonitor
from social_monitor.reddit_monitor import RedditMonitor

def check_api_credentials():
    """Check if real API credentials are configured."""
    print("🔑 Checking API Credentials...")
    
    config = load_config()
    apis = config.get('apis', {})
    
    # Check Twitter/X
    twitter_token = apis.get('twitter', {}).get('bearer_token', '')
    if twitter_token and twitter_token != 'your_twitter_bearer_token_here':
        print("   ✅ Twitter/X API configured")
        twitter_ready = True
    else:
        print("   ❌ Twitter/X API not configured")
        twitter_ready = False
    
    # Check Reddit
    reddit_id = apis.get('reddit', {}).get('client_id', '')
    reddit_secret = apis.get('reddit', {}).get('client_secret', '')
    if (reddit_id and reddit_id != 'your_reddit_client_id_here' and 
        reddit_secret and reddit_secret != 'your_reddit_client_secret_here'):
        print("   ✅ Reddit API configured")
        reddit_ready = True
    else:
        print("   ❌ Reddit API not configured")
        reddit_ready = False
    
    # Check Betfair
    betfair_key = apis.get('betfair', {}).get('app_key', '')
    if betfair_key and betfair_key != 'your_betfair_app_key_here':
        print("   ✅ Betfair API configured")
        betfair_ready = True
    else:
        print("   ❌ Betfair API not configured")
        betfair_ready = False
    
    return {
        'twitter': twitter_ready,
        'reddit': reddit_ready,
        'betfair': betfair_ready
    }

def setup_real_database():
    """Create production database for real data."""
    print("\n📊 Setting up Production Database...")
    
    # Create production database
    prod_db = StakeBrainDB("data/stakebrain_production.db")
    print("   ✅ Production database created: data/stakebrain_production.db")
    
    # Update config to use production database
    updates = {
        'database': {
            'path': 'data/stakebrain_production.db'
        }
    }
    update_config("config/config.yaml", updates)
    print("   ✅ Configuration updated to use production database")
    
    prod_db.close()
    return True

def test_odds_scraping():
    """Test real odds scraping capability."""
    print("\n🕷️ Testing Odds Scraping...")
    
    try:
        config = load_config()
        scraper = OddsPortalScraper(config)
        
        # Test scraping upcoming fixtures
        print("   🔍 Attempting to scrape upcoming soccer fixtures...")
        fixtures = scraper.get_upcoming_fixtures(sport='soccer', days_ahead=1)
        
        if fixtures:
            print(f"   ✅ Successfully scraped {len(fixtures)} fixtures")
            print(f"   📋 Sample fixture: {fixtures[0] if fixtures else 'None'}")
            return True
        else:
            print("   ⚠️ No fixtures found (may need VPN or different approach)")
            return False
            
    except Exception as e:
        print(f"   ❌ Odds scraping failed: {e}")
        return False

def test_social_monitoring(api_status):
    """Test social media monitoring."""
    print("\n📱 Testing Social Media Monitoring...")
    
    config = load_config()
    
    # Test Twitter if configured
    if api_status['twitter']:
        try:
            twitter_monitor = TwitterMonitor(config)
            print("   ✅ Twitter monitor initialized successfully")
        except Exception as e:
            print(f"   ❌ Twitter monitor failed: {e}")
    
    # Test Reddit if configured
    if api_status['reddit']:
        try:
            reddit_monitor = RedditMonitor(config)
            print("   ✅ Reddit monitor initialized successfully")
        except Exception as e:
            print(f"   ❌ Reddit monitor failed: {e}")
    
    if not any(api_status.values()):
        print("   ⚠️ No social media APIs configured")

def create_real_data_collection_script():
    """Create script for ongoing real data collection."""
    print("\n📝 Creating Real Data Collection Script...")
    
    script_content = '''#!/usr/bin/env python3
"""
Real data collection script for StakeBrain.
Run this regularly to collect live data.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB
from scrapers.odds_scraper import OddsPortalScraper
from social_monitor.social_monitor import SocialMonitor

def collect_real_data():
    """Collect real data from all sources."""
    print(f"🔄 Starting real data collection at {datetime.now()}")
    
    config = load_config()
    db = StakeBrainDB(config['database']['path'])
    
    # Collect odds data
    print("📊 Collecting odds data...")
    scraper = OddsPortalScraper(config)
    
    for sport in ['soccer', 'tennis']:
        fixtures = scraper.get_upcoming_fixtures(sport=sport)
        print(f"   Found {len(fixtures)} {sport} fixtures")
        
        # Store fixtures in database
        for fixture in fixtures:
            # Insert fixture logic here
            pass
    
    # Collect social signals
    print("📱 Collecting social signals...")
    social_monitor = SocialMonitor(config)
    signals = social_monitor.collect_signals()
    print(f"   Found {len(signals)} social signals")
    
    db.close()
    print("✅ Real data collection completed")

if __name__ == "__main__":
    collect_real_data()
'''
    
    with open("collect_real_data.py", "w") as f:
        f.write(script_content)
    
    print("   ✅ Created collect_real_data.py")

def main():
    """Main function to activate real data sources."""
    print("🚀 StakeBrain Real Data Activation")
    print("=" * 50)
    
    # Step 1: Check API credentials
    api_status = check_api_credentials()
    
    # Step 2: Setup production database
    setup_real_database()
    
    # Step 3: Test odds scraping
    odds_working = test_odds_scraping()
    
    # Step 4: Test social monitoring
    test_social_monitoring(api_status)
    
    # Step 5: Create data collection script
    create_real_data_collection_script()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 REAL DATA ACTIVATION SUMMARY")
    print("=" * 50)
    
    print(f"🔑 API Status:")
    for api, status in api_status.items():
        status_icon = "✅" if status else "❌"
        print(f"   {status_icon} {api.title()}: {'Ready' if status else 'Needs Configuration'}")
    
    print(f"\n🕷️ Odds Scraping: {'✅ Working' if odds_working else '❌ Needs Setup'}")
    print(f"📊 Production Database: ✅ Created")
    print(f"📝 Collection Script: ✅ Created")
    
    print("\n🎯 NEXT STEPS:")
    print("1. Configure missing API keys in config/config.yaml")
    print("2. Run 'python collect_real_data.py' to start collecting real data")
    print("3. Update dashboard to use production database")
    print("4. Set up scheduled data collection (cron job)")
    
    if not any(api_status.values()) and not odds_working:
        print("\n⚠️ WARNING: No real data sources are currently working!")
        print("   The system will continue using demo data until APIs are configured.")

if __name__ == "__main__":
    main()
