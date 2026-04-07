#!/usr/bin/env python3
"""
Debug the soccer API to see what data we're getting.
"""

import sys
import requests
import json
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config

def debug_football_data_api():
    """Debug what we're getting from Football-Data.org API."""
    print("🔍 DEBUGGING FOOTBALL-DATA.ORG API")
    print("=" * 80)
    
    config = load_config()
    api_key = config.get('apis', {}).get('football_data', {}).get('api_key', '')
    
    if not api_key or api_key == 'your_football_data_api_key_here':
        print("❌ API key not configured")
        return
    
    headers = {'X-Auth-Token': api_key}
    base_url = "https://api.football-data.org/v4"
    
    # Test with Premier League
    comp_code = 'PL'
    print(f"📊 Testing {comp_code} (Premier League)...")
    
    try:
        # Get upcoming matches
        matches_response = requests.get(
            f"{base_url}/competitions/{comp_code}/matches",
            headers=headers,
            params={
                'status': 'SCHEDULED,TIMED',
                'dateFrom': datetime.now().strftime('%Y-%m-%d'),
                'dateTo': (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
            },
            timeout=15
        )
        
        print(f"Status Code: {matches_response.status_code}")
        
        if matches_response.status_code == 200:
            matches_data = matches_response.json()
            matches = matches_data.get('matches', [])
            
            print(f"Found {len(matches)} matches")
            
            # Show first few matches in detail
            for i, match in enumerate(matches[:3]):
                print(f"\n📋 MATCH {i+1}:")
                print(f"   Raw data: {json.dumps(match, indent=2)}")
                
                home_team = match.get('homeTeam', {}).get('name', 'N/A')
                away_team = match.get('awayTeam', {}).get('name', 'N/A')
                match_date = match.get('utcDate', 'N/A')
                status = match.get('status', 'N/A')
                
                print(f"   Parsed:")
                print(f"     Home: {home_team}")
                print(f"     Away: {away_team}")
                print(f"     Date: {match_date}")
                print(f"     Status: {status}")
        
        elif matches_response.status_code == 403:
            print("❌ API key invalid or expired")
            
        elif matches_response.status_code == 429:
            print("❌ Rate limited")
            
        else:
            print(f"❌ API error: {matches_response.status_code}")
            print(f"Response: {matches_response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def test_free_bundesliga_api():
    """Test the free OpenLigaDB API."""
    print(f"\n🇩🇪 TESTING OPENLIGADB (FREE)")
    print("=" * 50)
    
    try:
        # Get current Bundesliga season
        current_season = datetime.now().year
        if datetime.now().month < 8:
            current_season -= 1
        
        url = f"https://api.openligadb.de/getmatchdata/bl1/{current_season}"
        print(f"URL: {url}")
        
        response = requests.get(url, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            matches = response.json()
            
            # Filter for upcoming matches
            upcoming_matches = []
            for match in matches:
                match_date_str = match.get('matchDateTime', '')
                if match_date_str:
                    try:
                        match_date = datetime.fromisoformat(match_date_str.replace('Z', '+00:00'))
                        if match_date > datetime.now() and not match.get('matchIsFinished', True):
                            upcoming_matches.append(match)
                    except:
                        continue
            
            print(f"Total matches: {len(matches)}")
            print(f"Upcoming matches: {len(upcoming_matches)}")
            
            # Show first upcoming match
            if upcoming_matches:
                match = upcoming_matches[0]
                print(f"\n📋 SAMPLE UPCOMING MATCH:")
                print(f"   Raw data: {json.dumps(match, indent=2)}")
                
                home_team = match.get('team1', {}).get('teamName', 'N/A')
                away_team = match.get('team2', {}).get('teamName', 'N/A')
                match_date = match.get('matchDateTime', 'N/A')
                is_finished = match.get('matchIsFinished', True)
                
                print(f"   Parsed:")
                print(f"     Home: {home_team}")
                print(f"     Away: {away_team}")
                print(f"     Date: {match_date}")
                print(f"     Finished: {is_finished}")
            
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main debug function."""
    debug_football_data_api()
    test_free_bundesliga_api()
    
    print(f"\n🎯 SUMMARY")
    print("=" * 30)
    print("This debug script shows:")
    print("1. What data structure we get from APIs")
    print("2. Whether API keys are working")
    print("3. What upcoming matches are available")
    print("4. How to parse the data correctly")

if __name__ == "__main__":
    main()
