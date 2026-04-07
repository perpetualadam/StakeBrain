#!/usr/bin/env python3
"""
Test the new competition codes for Enhancement #2
"""

import requests
import time
import json
from config.settings import load_config

def test_competition_codes():
    """Test access to the 5 new competition codes."""
    print('TESTING NEW COMPETITION CODES FOR ENHANCEMENT #2')
    print('=' * 60)
    
    config = load_config()
    api_key = config.get('apis', {}).get('football_data', {}).get('api_key', '')
    
    if not api_key or api_key == 'your_football_data_api_key_here':
        print("❌ Football-Data.org API key not configured")
        return False
    
    headers = {'X-Auth-Token': api_key}
    base_url = "https://api.football-data.org/v4"
    
    # New competitions to test
    new_competitions = {
        'FAC': {'id': 2055, 'name': 'FA Cup', 'country': 'England'},
        'FLC': {'id': 2139, 'name': 'Football League Cup', 'country': 'England'},
        'CDR': {'id': 2079, 'name': 'Copa del Rey', 'country': 'Spain'},
        'EL': {'id': 2146, 'name': 'UEFA Europa League', 'country': 'Europe'},
        'UCL': {'id': 2154, 'name': 'UEFA Conference League', 'country': 'Europe'}
    }
    
    results = {}
    
    for code, info in new_competitions.items():
        print(f"\n🔍 Testing {info['name']} ({code})...")
        
        try:
            # Test competition info
            comp_url = f"{base_url}/competitions/{info['id']}"
            response = requests.get(comp_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                comp_data = response.json()
                print(f"   ✅ Competition accessible")
                print(f"   📋 Name: {comp_data.get('name', 'N/A')}")
                print(f"   🏆 Type: {comp_data.get('type', 'N/A')}")
                print(f"   🌍 Area: {comp_data.get('area', {}).get('name', 'N/A')}")
                
                # Test matches endpoint
                matches_url = f"{base_url}/competitions/{info['id']}/matches"
                matches_response = requests.get(matches_url, headers=headers, timeout=10)
                
                if matches_response.status_code == 200:
                    matches_data = matches_response.json()
                    matches = matches_data.get('matches', [])
                    print(f"   ⚽ Matches available: {len(matches)}")
                    
                    # Check for upcoming matches
                    upcoming = [m for m in matches if m.get('status') in ['SCHEDULED', 'TIMED']]
                    finished = [m for m in matches if m.get('status') == 'FINISHED']
                    
                    print(f"   📅 Upcoming matches: {len(upcoming)}")
                    print(f"   ✅ Finished matches: {len(finished)}")
                    
                    # Sample match data
                    if matches:
                        sample = matches[0]
                        print(f"   📋 Sample match: {sample.get('homeTeam', {}).get('name', 'N/A')} vs {sample.get('awayTeam', {}).get('name', 'N/A')}")
                        print(f"   📅 Date: {sample.get('utcDate', 'N/A')}")
                        print(f"   🏟️ Status: {sample.get('status', 'N/A')}")
                    
                    results[code] = {
                        'accessible': True,
                        'total_matches': len(matches),
                        'upcoming_matches': len(upcoming),
                        'finished_matches': len(finished),
                        'competition_name': comp_data.get('name', 'N/A'),
                        'competition_type': comp_data.get('type', 'N/A')
                    }
                    
                elif matches_response.status_code == 403:
                    print(f"   ❌ Matches endpoint forbidden (may require paid tier)")
                    results[code] = {'accessible': False, 'error': 'Forbidden - may require paid tier'}
                    
                elif matches_response.status_code == 429:
                    print(f"   ⚠️ Rate limited - waiting...")
                    time.sleep(60)
                    results[code] = {'accessible': False, 'error': 'Rate limited'}
                    
                else:
                    print(f"   ❌ Matches endpoint error: {matches_response.status_code}")
                    results[code] = {'accessible': False, 'error': f'HTTP {matches_response.status_code}'}
                    
            elif response.status_code == 403:
                print(f"   ❌ Competition forbidden (may require paid tier)")
                results[code] = {'accessible': False, 'error': 'Forbidden - may require paid tier'}
                
            elif response.status_code == 429:
                print(f"   ⚠️ Rate limited - waiting...")
                time.sleep(60)
                results[code] = {'accessible': False, 'error': 'Rate limited'}
                
            else:
                print(f"   ❌ Competition error: {response.status_code}")
                results[code] = {'accessible': False, 'error': f'HTTP {response.status_code}'}
            
            # Rate limiting - 10 requests per minute
            print(f"   ⏱️ Waiting 6 seconds for rate limiting...")
            time.sleep(6)
            
        except Exception as e:
            print(f"   ❌ Error testing {code}: {e}")
            results[code] = {'accessible': False, 'error': str(e)}
    
    # Summary
    print(f"\n📊 TESTING SUMMARY:")
    print(f"=" * 60)
    
    accessible_count = 0
    for code, result in results.items():
        comp_info = new_competitions[code]
        if result.get('accessible', False):
            accessible_count += 1
            print(f"✅ {comp_info['name']} ({code})")
            print(f"   📊 {result['total_matches']} total matches ({result['upcoming_matches']} upcoming)")
        else:
            print(f"❌ {comp_info['name']} ({code})")
            print(f"   ⚠️ {result.get('error', 'Unknown error')}")
    
    print(f"\n🎯 RESULT: {accessible_count}/5 competitions accessible")
    
    if accessible_count >= 3:
        print(f"✅ Sufficient competitions available for Enhancement #2")
        return True
    else:
        print(f"⚠️ Limited competition access - may need to adjust scope")
        return False

def test_current_competitions():
    """Test current competitions for comparison."""
    print(f"\n🔍 TESTING CURRENT COMPETITIONS (for comparison):")
    
    config = load_config()
    api_key = config.get('apis', {}).get('football_data', {}).get('api_key', '')
    headers = {'X-Auth-Token': api_key}
    base_url = "https://api.football-data.org/v4"
    
    current_competitions = {
        'PL': {'id': 2021, 'name': 'Premier League'},
        'BL1': {'id': 2002, 'name': 'Bundesliga'},
        'PD': {'id': 2014, 'name': 'Primera Division'},
        'SA': {'id': 2019, 'name': 'Serie A'},
        'FL1': {'id': 2015, 'name': 'Ligue 1'},
        'CL': {'id': 2001, 'name': 'UEFA Champions League'}
    }
    
    for code, info in current_competitions.items():
        try:
            matches_url = f"{base_url}/competitions/{info['id']}/matches"
            response = requests.get(matches_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                matches = response.json().get('matches', [])
                print(f"   ✅ {info['name']} ({code}): {len(matches)} matches")
            else:
                print(f"   ❌ {info['name']} ({code}): HTTP {response.status_code}")
            
            time.sleep(6)  # Rate limiting
            
        except Exception as e:
            print(f"   ❌ {info['name']} ({code}): {e}")

if __name__ == "__main__":
    success = test_competition_codes()
    test_current_competitions()
    
    if success:
        print(f"\n🎉 Ready to proceed with Enhancement #2 implementation!")
    else:
        print(f"\n⚠️ May need to adjust Enhancement #2 scope based on API limitations")
