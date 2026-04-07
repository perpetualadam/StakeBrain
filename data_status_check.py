#!/usr/bin/env python3
"""
Simple script to check current data status in StakeBrain.
"""

import sys
import os
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

def check_current_data():
    """Check what data is currently in the system."""
    print("🔍 StakeBrain Data Status Check")
    print("=" * 40)
    
    # Check configuration
    config = load_config()
    db_path = config.get('database', {}).get('path', 'data/stakebrain.db')
    print(f"📊 Database: {db_path}")
    
    # Check if database exists
    if not Path(db_path).exists():
        print("❌ Database file does not exist")
        return
    
    # Connect to database
    db = StakeBrainDB(db_path)
    
    # Check fixtures
    fixtures_query = "SELECT COUNT(*) FROM fixtures"
    cursor = db.connection.execute(fixtures_query)
    fixture_count = cursor.fetchone()[0]
    print(f"🏟️ Fixtures: {fixture_count}")
    
    # Check odds
    odds_query = "SELECT COUNT(*), bookmaker FROM odds GROUP BY bookmaker"
    cursor = db.connection.execute(odds_query)
    odds_data = cursor.fetchall()
    
    print(f"💰 Odds:")
    for count, bookmaker in odds_data:
        print(f"   - {bookmaker}: {count} odds")
    
    # Check predictions
    pred_query = "SELECT COUNT(*), model_name FROM predictions GROUP BY model_name"
    cursor = db.connection.execute(pred_query)
    pred_data = cursor.fetchall()
    
    print(f"🧠 Predictions:")
    for count, model in pred_data:
        print(f"   - {model}: {count} predictions")
    
    # Check bets
    bets_query = "SELECT COUNT(*) FROM bets"
    cursor = db.connection.execute(bets_query)
    bet_count = cursor.fetchone()[0]
    print(f"🎯 Bets: {bet_count}")
    
    # Check social signals
    social_query = "SELECT COUNT(*) FROM social_signals"
    cursor = db.connection.execute(social_query)
    social_count = cursor.fetchone()[0]
    print(f"📱 Social Signals: {social_count}")
    
    # Determine data type
    print(f"\n📋 DATA TYPE ANALYSIS:")
    
    is_demo_data = False
    
    # Check for demo indicators
    if odds_data:
        for count, bookmaker in odds_data:
            if 'Demo' in bookmaker:
                is_demo_data = True
                break
    
    if pred_data:
        for count, model in pred_data:
            if 'Demo' in model:
                is_demo_data = True
                break
    
    if is_demo_data:
        print("🚨 DEMO/FAKE DATA DETECTED")
        print("   ❌ This is synthetic data for testing only")
        print("   ❌ DO NOT use for actual betting decisions")
        print("   ❌ Models trained on this data are not reliable")
    else:
        print("✅ APPEARS TO BE REAL DATA")
        print("   ✅ No obvious demo markers found")
        print("   ⚠️ Still verify data sources manually")
    
    # Check API configuration
    print(f"\n🔑 API CONFIGURATION:")
    apis = config.get('apis', {})
    
    twitter_token = apis.get('twitter', {}).get('bearer_token', '')
    if twitter_token and 'your_twitter' not in twitter_token:
        print("   ✅ Twitter API: Configured")
    else:
        print("   ❌ Twitter API: Not configured")
    
    reddit_id = apis.get('reddit', {}).get('client_id', '')
    if reddit_id and 'your_reddit' not in reddit_id:
        print("   ✅ Reddit API: Configured")
    else:
        print("   ❌ Reddit API: Not configured")
    
    betfair_key = apis.get('betfair', {}).get('app_key', '')
    if betfair_key and 'your_betfair' not in betfair_key:
        print("   ✅ Betfair API: Configured")
    else:
        print("   ❌ Betfair API: Not configured")
    
    db.close()
    
    # Summary
    print(f"\n🎯 SUMMARY:")
    if is_demo_data:
        print("   🚨 SYSTEM IS USING DEMO DATA")
        print("   📖 Read REAL_DATA_GUIDE.md to activate real data")
        print("   🔧 Configure APIs in config/config.yaml")
        print("   ⚠️ Do not use for actual betting until real data is active")
    else:
        print("   ✅ System appears to have real data")
        print("   🔍 Verify data sources are working correctly")
        print("   📊 Monitor data freshness and quality")

if __name__ == "__main__":
    check_current_data()
