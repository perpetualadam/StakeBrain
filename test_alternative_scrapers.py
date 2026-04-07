#!/usr/bin/env python3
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
        print("\n✅ At least one alternative source is working")
    else:
        print("\n❌ No alternative sources are working")
