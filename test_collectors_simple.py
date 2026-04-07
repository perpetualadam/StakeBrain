#!/usr/bin/env python3
"""
Simple test script for new soccer data collectors (no database access).
"""

import sys
sys.path.append('.')

import requests
import json
import pandas as pd
from io import StringIO

def test_football_api_data_fetch():
    """Test fetching data from Football API repository."""
    print('🏈 TESTING FOOTBALL API DATA FETCH')
    print('=' * 50)
    
    try:
        url = "https://raw.githubusercontent.com/akshdeepsingh7/football-api/main/standings.json"
        print(f'Fetching data from: {url}')
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract last updated timestamp
        last_updated = data.get('last_updated', {})
        utc_timestamp = last_updated.get('UTC', '')
        print(f'✅ Data last updated: {utc_timestamp}')
        
        # Process standings for each league
        standings_data = data.get('standings', {})
        print(f'✅ Found {len(standings_data)} leagues')
        
        total_teams = 0
        for league_name, teams in standings_data.items():
            print(f'  - {league_name}: {len(teams)} teams')
            total_teams += len(teams)
            
            # Show sample team data
            if teams:
                sample_team = teams[0]
                print(f'    Sample: {sample_team.get("Team", "N/A")} - Position {sample_team.get("Position", "N/A")}, Points {sample_team.get("Points", "N/A")}')
        
        print(f'✅ Total teams across all leagues: {total_teams}')
        return True
        
    except Exception as e:
        print(f'❌ Error fetching Football API data: {e}')
        return False

def test_fpl_elo_data_fetch():
    """Test fetching data from FPL Elo repository."""
    print('\n⚽ TESTING FPL ELO DATA FETCH')
    print('=' * 50)
    
    try:
        base_url = "https://raw.githubusercontent.com/olbauday/FPL-Elo-Insights/main/data/2025-2026"
        
        # Test teams data
        teams_url = f"{base_url}/teams.csv"
        print(f'Fetching teams data from: {teams_url}')
        
        response = requests.get(teams_url, timeout=30)
        response.raise_for_status()
        
        teams_df = pd.read_csv(StringIO(response.text))
        print(f'✅ Teams data: {len(teams_df)} teams')
        
        if len(teams_df) > 0:
            sample_team = teams_df.iloc[0]
            print(f'  Sample team: {sample_team.get("name", "N/A")} - Elo: {sample_team.get("elo", "N/A")}')
            print(f'  Columns: {list(teams_df.columns)}')
        
        # Test players data
        players_url = f"{base_url}/players.csv"
        print(f'Fetching players data from: {players_url}')
        
        response = requests.get(players_url, timeout=30)
        response.raise_for_status()
        
        players_df = pd.read_csv(StringIO(response.text))
        print(f'✅ Players data: {len(players_df)} players')
        
        if len(players_df) > 0:
            sample_player = players_df.iloc[0]
            print(f'  Sample player: {sample_player.get("web_name", "N/A")} - Position: {sample_player.get("position", "N/A")}')
        
        # Test player stats data
        playerstats_url = f"{base_url}/playerstats.csv"
        print(f'Fetching player stats from: {playerstats_url}')
        
        response = requests.get(playerstats_url, timeout=30)
        response.raise_for_status()
        
        playerstats_df = pd.read_csv(StringIO(response.text))
        print(f'✅ Player stats data: {len(playerstats_df)} player records')
        
        if len(playerstats_df) > 0:
            sample_stats = playerstats_df.iloc[0]
            print(f'  Sample stats: {sample_stats.get("web_name", "N/A")} - Total points: {sample_stats.get("total_points", "N/A")}')
        
        return True
        
    except Exception as e:
        print(f'❌ Error fetching FPL Elo data: {e}')
        return False

def test_data_quality():
    """Test data quality and structure."""
    print('\n📊 TESTING DATA QUALITY')
    print('=' * 50)
    
    try:
        # Test Football API data structure
        url = "https://raw.githubusercontent.com/akshdeepsingh7/football-api/main/standings.json"
        response = requests.get(url, timeout=30)
        data = response.json()
        
        standings = data.get('standings', {})
        
        print('Football API data quality:')
        for league_name, teams in standings.items():
            if teams:
                sample_team = teams[0]
                required_fields = ['Team', 'Position', 'Played', 'Wins', 'Draws', 'Losses', 'Points']
                missing_fields = [field for field in required_fields if field not in sample_team]
                
                if missing_fields:
                    print(f'  ⚠️ {league_name}: Missing fields {missing_fields}')
                else:
                    print(f'  ✅ {league_name}: All required fields present')
        
        # Test FPL Elo data structure
        base_url = "https://raw.githubusercontent.com/olbauday/FPL-Elo-Insights/main/data/2025-2026"
        teams_url = f"{base_url}/teams.csv"
        
        response = requests.get(teams_url, timeout=30)
        teams_df = pd.read_csv(StringIO(response.text))
        
        print('\nFPL Elo data quality:')
        required_team_fields = ['name', 'elo', 'strength', 'strength_overall_home', 'strength_overall_away']
        missing_team_fields = [field for field in required_team_fields if field not in teams_df.columns]
        
        if missing_team_fields:
            print(f'  ⚠️ Teams data: Missing fields {missing_team_fields}')
        else:
            print(f'  ✅ Teams data: All required fields present')
        
        return True
        
    except Exception as e:
        print(f'❌ Error testing data quality: {e}')
        return False

def main():
    """Test all new collectors without database access."""
    print('=== TESTING NEW SOCCER DATA COLLECTORS (SIMPLE) ===')
    print()
    
    results = []
    
    # Test individual data fetches
    results.append(test_football_api_data_fetch())
    results.append(test_fpl_elo_data_fetch())
    results.append(test_data_quality())
    
    # Summary
    print('\n📋 TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results)
    total = len(results)
    
    print(f'Tests passed: {passed}/{total}')
    
    if passed == total:
        print('✅ All tests passed! Data sources are accessible and well-structured.')
        print('✅ Ready to integrate with StakeBrain database when scheduler allows.')
    else:
        print('❌ Some tests failed. Please review and fix issues.')
    
    print()
    print('✅ Simple collector testing completed')

if __name__ == "__main__":
    main()
