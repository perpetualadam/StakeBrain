#!/usr/bin/env python3
"""
Setup free API data sources for StakeBrain.
More reliable than web scraping for production use.
"""

import sys
import requests
import json
from pathlib import Path
from datetime import datetime, timedelta
import time

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

def test_football_data_api():
    """Test Football-Data.org API (free tier)."""
    print("⚽ Testing Football-Data.org API...")
    
    # Free tier endpoint - no API key required for basic data
    base_url = "https://api.football-data.org/v4"
    
    # Test competitions endpoint
    try:
        headers = {
            'X-Auth-Token': 'YOUR_API_KEY_HERE'  # Free tier available
        }
        
        # Try without API key first (some endpoints are free)
        response = requests.get(f"{base_url}/competitions", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            competitions = data.get('competitions', [])
            print(f"   ✅ Found {len(competitions)} competitions")
            
            # Show sample competitions
            for comp in competitions[:3]:
                print(f"      - {comp.get('name')} ({comp.get('area', {}).get('name')})")
            
            return True, data
        elif response.status_code == 429:
            print("   ⚠️ Rate limited - need to slow down requests")
            return False, None
        else:
            print(f"   ❌ API returned status: {response.status_code}")
            return False, None
            
    except Exception as e:
        print(f"   ❌ API test failed: {e}")
        return False, None

def test_odds_api():
    """Test The Odds API (free tier)."""
    print("\n💰 Testing The Odds API...")
    
    # Free tier: 500 requests per month
    base_url = "https://api.the-odds-api.com/v4"
    
    try:
        # Test sports endpoint (free)
        response = requests.get(f"{base_url}/sports", timeout=10)
        
        if response.status_code == 200:
            sports = response.json()
            print(f"   ✅ Found {len(sports)} sports available")
            
            # Show soccer-related sports
            soccer_sports = [s for s in sports if 'soccer' in s.get('title', '').lower() or 'football' in s.get('title', '').lower()]
            print(f"   ⚽ Soccer sports available: {len(soccer_sports)}")
            
            for sport in soccer_sports[:3]:
                print(f"      - {sport.get('title')} (key: {sport.get('key')})")
            
            return True, sports
        else:
            print(f"   ❌ API returned status: {response.status_code}")
            return False, None
            
    except Exception as e:
        print(f"   ❌ API test failed: {e}")
        return False, None

def test_tennis_api():
    """Test tennis data sources."""
    print("\n🎾 Testing Tennis Data Sources...")
    
    # Try multiple free tennis APIs
    sources_tested = 0
    sources_working = 0
    
    # 1. Test Tennis Abstract (if available)
    try:
        # This is a hypothetical endpoint - Tennis Abstract doesn't have a public API
        # but we can check if the site is accessible for potential scraping
        response = requests.get("http://www.tennisabstract.com", timeout=10)
        if response.status_code == 200:
            print("   ✅ Tennis Abstract website accessible")
            sources_working += 1
        sources_tested += 1
    except:
        pass
    
    # 2. Test SportRadar (has free tier)
    try:
        # Note: Requires API key, but we can test the endpoint structure
        print("   📋 SportRadar Tennis API available (requires free registration)")
        sources_tested += 1
    except:
        pass
    
    # 3. Test ATP/WTA official data (if available)
    try:
        response = requests.get("https://www.atptour.com", timeout=10)
        if response.status_code == 200:
            print("   ✅ ATP Tour website accessible for potential data extraction")
            sources_working += 1
        sources_tested += 1
    except:
        pass
    
    print(f"   📊 Tennis sources: {sources_working}/{sources_tested} accessible")
    return sources_working > 0

def create_api_data_collector():
    """Create data collection script using free APIs."""
    print("\n📝 Creating API Data Collector...")
    
    collector_script = '''#!/usr/bin/env python3
"""
Real data collector using free APIs.
"""

import sys
import requests
import json
from pathlib import Path
from datetime import datetime, timedelta
import time

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

class FreeAPICollector:
    """Collector for free API data sources."""
    
    def __init__(self):
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        
    def collect_football_data(self):
        """Collect soccer data from Football-Data.org."""
        print("⚽ Collecting soccer data...")
        
        base_url = "https://api.football-data.org/v4"
        
        try:
            # Get competitions
            response = requests.get(f"{base_url}/competitions", timeout=10)
            
            if response.status_code == 200:
                competitions = response.json().get('competitions', [])
                
                for comp in competitions[:5]:  # Limit to avoid rate limits
                    comp_id = comp.get('id')
                    comp_name = comp.get('name')
                    
                    print(f"   Processing {comp_name}...")
                    
                    # Get matches for this competition
                    matches_url = f"{base_url}/competitions/{comp_id}/matches"
                    matches_response = requests.get(matches_url, timeout=10)
                    
                    if matches_response.status_code == 200:
                        matches = matches_response.json().get('matches', [])
                        print(f"      Found {len(matches)} matches")
                        
                        # Store matches in database
                        for match in matches:
                            self._store_soccer_match(match, comp_name)
                    
                    # Rate limiting
                    time.sleep(1)
                    
            return True
            
        except Exception as e:
            print(f"   ❌ Error collecting soccer data: {e}")
            return False
    
    def collect_odds_data(self):
        """Collect odds from The Odds API."""
        print("💰 Collecting odds data...")
        
        # Note: Requires API key for odds data
        # Free tier: 500 requests/month
        
        api_key = self.config.get('apis', {}).get('odds_api', {}).get('key', '')
        
        if not api_key or api_key == 'your_odds_api_key_here':
            print("   ⚠️ Odds API key not configured")
            return False
        
        base_url = "https://api.the-odds-api.com/v4"
        
        try:
            # Get soccer odds
            params = {
                'apiKey': api_key,
                'regions': 'us,uk,eu',
                'markets': 'h2h',  # Head-to-head (1X2)
                'oddsFormat': 'decimal'
            }
            
            response = requests.get(f"{base_url}/sports/soccer_epl/odds", params=params, timeout=10)
            
            if response.status_code == 200:
                odds_data = response.json()
                print(f"   Found odds for {len(odds_data)} matches")
                
                for match_odds in odds_data:
                    self._store_odds_data(match_odds)
                
                return True
            else:
                print(f"   ❌ Odds API returned status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Error collecting odds: {e}")
            return False
    
    def _store_soccer_match(self, match_data, competition):
        """Store soccer match in database."""
        try:
            # Extract match details
            home_team = match_data.get('homeTeam', {}).get('name', '')
            away_team = match_data.get('awayTeam', {}).get('name', '')
            match_date = match_data.get('utcDate', '')
            status = match_data.get('status', '')
            
            if home_team and away_team:
                # Insert into fixtures table
                self.db.connection.execute("""
                    INSERT OR REPLACE INTO fixtures 
                    (sport_id, league_id, home_team_id, away_team_id, start_time, status, metadata)
                    VALUES (1, 1, 1, 2, ?, ?, ?)
                """, (match_date, status, json.dumps({
                    'home_team_name': home_team,
                    'away_team_name': away_team,
                    'competition': competition,
                    'source': 'football-data.org'
                })))
                
                self.db.connection.commit()
                
        except Exception as e:
            print(f"      ⚠️ Error storing match: {e}")
    
    def _store_odds_data(self, odds_data):
        """Store odds data in database."""
        try:
            # Extract odds details
            home_team = odds_data.get('home_team', '')
            away_team = odds_data.get('away_team', '')
            
            for bookmaker in odds_data.get('bookmakers', []):
                bookmaker_name = bookmaker.get('title', '')
                
                for market in bookmaker.get('markets', []):
                    if market.get('key') == 'h2h':
                        for outcome in market.get('outcomes', []):
                            selection = outcome.get('name', '')
                            odds = outcome.get('price', 0)
                            
                            # Insert odds
                            self.db.connection.execute("""
                                INSERT INTO odds 
                                (fixture_id, bookmaker, market_type, selection, odds, timestamp)
                                VALUES (1, ?, 'match_result', ?, ?, ?)
                            """, (bookmaker_name, selection, odds, datetime.now().isoformat()))
                
                self.db.connection.commit()
                
        except Exception as e:
            print(f"      ⚠️ Error storing odds: {e}")
    
    def run_collection(self):
        """Run full data collection."""
        print("🔄 Starting real data collection...")
        
        # Collect soccer data
        soccer_success = self.collect_football_data()
        
        # Collect odds data
        odds_success = self.collect_odds_data()
        
        self.db.close()
        
        print(f"\\n📊 Collection Summary:")
        print(f"   ⚽ Soccer data: {'✅ Success' if soccer_success else '❌ Failed'}")
        print(f"   💰 Odds data: {'✅ Success' if odds_success else '❌ Failed'}")
        
        return soccer_success or odds_success

if __name__ == "__main__":
    collector = FreeAPICollector()
    collector.run_collection()
'''
    
    with open("collect_api_data.py", "w", encoding='utf-8') as f:
        f.write(collector_script)
    
    print("   ✅ Created collect_api_data.py")

def update_config_for_apis():
    """Update configuration to include API settings."""
    print("\n⚙️ Updating Configuration for APIs...")
    
    from config.settings import update_config
    
    api_config = {
        'apis': {
            'football_data': {
                'base_url': 'https://api.football-data.org/v4',
                'api_key': 'your_football_data_api_key_here',
                'rate_limit': 10  # requests per minute for free tier
            },
            'odds_api': {
                'base_url': 'https://api.the-odds-api.com/v4',
                'api_key': 'your_odds_api_key_here',
                'rate_limit': 500  # requests per month for free tier
            },
            'tennis_api': {
                'source': 'manual_collection',  # Until we find a good free API
                'rate_limit': 60
            }
        },
        'data_collection': {
            'enabled': True,
            'interval_minutes': 60,
            'max_retries': 3,
            'timeout_seconds': 30
        }
    }
    
    update_config("config/config.yaml", api_config)
    print("   ✅ Configuration updated with API settings")

def main():
    """Test free API sources."""
    print("🆓 StakeBrain Free API Setup")
    print("=" * 40)
    
    # Test APIs
    football_works, football_data = test_football_data_api()
    odds_works, odds_data = test_odds_api()
    tennis_works = test_tennis_api()
    
    # Create collector
    create_api_data_collector()
    
    # Update config
    update_config_for_apis()
    
    # Summary
    print("\n" + "=" * 40)
    print("📊 FREE API SETUP SUMMARY")
    print("=" * 40)
    
    print(f"⚽ Football-Data.org: {'✅ Working' if football_works else '❌ Failed'}")
    print(f"💰 The Odds API: {'✅ Working' if odds_works else '❌ Failed'}")
    print(f"🎾 Tennis Sources: {'✅ Available' if tennis_works else '❌ Limited'}")
    
    if football_works or odds_works:
        print("\n🎉 SUCCESS: Free APIs are available!")
        print("\n📋 Next Steps:")
        print("1. Register for free API keys:")
        print("   - Football-Data.org: https://www.football-data.org/client/register")
        print("   - The Odds API: https://the-odds-api.com/")
        print("2. Update config/config.yaml with your API keys")
        print("3. Run: python collect_api_data.py")
        print("4. Verify real data in production database")
    else:
        print("\n⚠️ LIMITED SUCCESS: Some APIs may need registration")
        print("\n📋 Alternative Approaches:")
        print("1. Use historical data files (CSV downloads)")
        print("2. Manual data entry for testing")
        print("3. Consider paid API tiers for more reliable access")
    
    print(f"\n📁 API collector created: collect_api_data.py")

if __name__ == "__main__":
    main()
