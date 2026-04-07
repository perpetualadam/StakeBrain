#!/usr/bin/env python3
"""
Test script for real odds scraping from OddsPortal.
Verifies that we can retrieve actual odds data from real bookmakers.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from scrapers.odds_scraper import OddsPortalScraper
from data.database import StakeBrainDB

def test_odds_portal_connection():
    """Test basic connection to OddsPortal."""
    print("🌐 Testing OddsPortal Connection...")
    
    config = load_config()
    scraper = OddsPortalScraper(config)
    
    try:
        # Test basic page access
        import requests
        response = requests.get("https://www.oddsportal.com", timeout=10)
        
        if response.status_code == 200:
            print("   ✅ OddsPortal is accessible")
            return True
        else:
            print(f"   ❌ OddsPortal returned status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Connection failed: {e}")
        return False

def test_soccer_fixtures_scraping():
    """Test scraping soccer fixtures."""
    print("\n⚽ Testing Soccer Fixtures Scraping...")
    
    config = load_config()
    scraper = OddsPortalScraper(config)
    
    try:
        fixtures = scraper.get_upcoming_fixtures(sport='soccer', days_ahead=1)
        
        if fixtures:
            print(f"   ✅ Found {len(fixtures)} soccer fixtures")
            
            # Display first fixture as example
            if fixtures:
                sample_fixture = fixtures[0]
                print(f"   📋 Sample fixture:")
                for key, value in sample_fixture.items():
                    print(f"      {key}: {value}")
                
                # Verify this is real data (not demo)
                if 'Demo' not in str(sample_fixture):
                    print("   ✅ Data appears to be real (no 'Demo' markers)")
                    return True, fixtures
                else:
                    print("   ❌ Data contains 'Demo' markers - may be test data")
                    return False, fixtures
            else:
                print("   ⚠️ No fixture details available")
                return False, fixtures
        else:
            print("   ❌ No fixtures found")
            return False, []
            
    except Exception as e:
        print(f"   ❌ Scraping failed: {e}")
        return False, []

def test_odds_scraping():
    """Test scraping odds data."""
    print("\n💰 Testing Odds Scraping...")
    
    config = load_config()
    scraper = OddsPortalScraper(config)
    
    try:
        # Try to get odds for recent fixtures
        odds_data = scraper.get_odds()
        
        if odds_data:
            print(f"   ✅ Found {len(odds_data)} odds entries")
            
            # Display sample odds
            if odds_data:
                sample_odds = odds_data[0]
                print(f"   📊 Sample odds:")
                for key, value in sample_odds.items():
                    print(f"      {key}: {value}")
                
                # Verify real bookmaker names
                bookmaker = sample_odds.get('bookmaker', '')
                if bookmaker and 'Demo' not in bookmaker:
                    print(f"   ✅ Real bookmaker detected: {bookmaker}")
                    return True, odds_data
                else:
                    print(f"   ❌ Suspicious bookmaker name: {bookmaker}")
                    return False, odds_data
            else:
                print("   ⚠️ No odds details available")
                return False, odds_data
        else:
            print("   ❌ No odds found")
            return False, []
            
    except Exception as e:
        print(f"   ❌ Odds scraping failed: {e}")
        return False, []

def create_alternative_scraper():
    """Create alternative scraper for testing."""
    print("\n🔧 Creating Alternative Scraper...")
    
    # Create a simple alternative scraper using a different approach
    alternative_script = '''#!/usr/bin/env python3
"""
Alternative odds scraper using different approach.
"""

import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime

def scrape_flashscore_soccer():
    """Scrape soccer data from Flashscore (alternative source)."""
    try:
        # Flashscore has a simpler structure
        url = "https://www.flashscore.com/football/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            print(f"✅ Flashscore accessible")
            
            # Basic parsing to verify we can get data
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for match elements (this is a simplified example)
            matches = soup.find_all('div', class_='event__match')
            
            if matches:
                print(f"✅ Found {len(matches)} potential matches")
                return True
            else:
                print("⚠️ No matches found in expected format")
                return False
        else:
            print(f"❌ Flashscore returned status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Flashscore scraping failed: {e}")
        return False

def scrape_bbc_sport():
    """Scrape from BBC Sport (reliable free source)."""
    try:
        url = "https://www.bbc.com/sport/football/scores-fixtures"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            print(f"✅ BBC Sport accessible")
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for fixture data
            fixtures = soup.find_all('article', class_='sp-c-fixture')
            
            if fixtures:
                print(f"✅ Found {len(fixtures)} fixtures on BBC Sport")
                return True
            else:
                print("⚠️ No fixtures found in expected BBC format")
                return False
        else:
            print(f"❌ BBC Sport returned status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ BBC Sport scraping failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing Alternative Data Sources")
    print("=" * 40)
    
    flashscore_works = scrape_flashscore_soccer()
    bbc_works = scrape_bbc_sport()
    
    if flashscore_works or bbc_works:
        print("\\n✅ At least one alternative source is working")
    else:
        print("\\n❌ No alternative sources are working")
'''
    
    with open("test_alternative_scrapers.py", "w", encoding='utf-8') as f:
        f.write(alternative_script)
    
    print("   ✅ Created test_alternative_scrapers.py")

def save_test_results(fixtures_data, odds_data):
    """Save test results for analysis."""
    print("\n💾 Saving Test Results...")
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'fixtures_count': len(fixtures_data),
        'odds_count': len(odds_data),
        'fixtures_sample': fixtures_data[:3] if fixtures_data else [],
        'odds_sample': odds_data[:3] if odds_data else []
    }
    
    with open("scraping_test_results.json", "w", encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str)
    
    print("   ✅ Results saved to scraping_test_results.json")

def main():
    """Run comprehensive odds scraping tests."""
    print("🕷️ StakeBrain Real Odds Scraping Test")
    print("=" * 50)
    
    # Setup logging
    config = load_config()
    setup_logging(config)
    
    # Test 1: Basic connection
    connection_ok = test_odds_portal_connection()
    
    # Test 2: Fixtures scraping
    fixtures_ok, fixtures_data = test_soccer_fixtures_scraping()
    
    # Test 3: Odds scraping
    odds_ok, odds_data = test_odds_scraping()
    
    # Test 4: Create alternative scrapers
    create_alternative_scraper()
    
    # Save results
    save_test_results(fixtures_data, odds_data)
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 SCRAPING TEST SUMMARY")
    print("=" * 50)
    
    print(f"🌐 OddsPortal Connection: {'✅ Working' if connection_ok else '❌ Failed'}")
    print(f"⚽ Fixtures Scraping: {'✅ Working' if fixtures_ok else '❌ Failed'}")
    print(f"💰 Odds Scraping: {'✅ Working' if odds_ok else '❌ Failed'}")
    
    if fixtures_ok and odds_ok:
        print("\n🎉 SUCCESS: Real odds scraping is working!")
        print("📋 Next steps:")
        print("   1. Set up automated collection schedule")
        print("   2. Create production database")
        print("   3. Start collecting real data")
    elif connection_ok:
        print("\n⚠️ PARTIAL SUCCESS: Connection works but scraping needs adjustment")
        print("📋 Next steps:")
        print("   1. Update scraper selectors for current OddsPortal structure")
        print("   2. Test alternative sources (run test_alternative_scrapers.py)")
        print("   3. Consider using different free sources")
    else:
        print("\n❌ FAILED: Cannot access OddsPortal")
        print("📋 Next steps:")
        print("   1. Check internet connection")
        print("   2. Try VPN if OddsPortal is blocked in your region")
        print("   3. Use alternative sources (run test_alternative_scrapers.py)")
    
    print(f"\n📁 Test results saved to: scraping_test_results.json")

if __name__ == "__main__":
    main()
