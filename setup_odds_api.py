#!/usr/bin/env python3
"""
Setup script for The Odds API integration in StakeBrain Enhancement #4.
Handles API key configuration and initial setup.
"""

import sys
import os
import yaml
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def setup_odds_api_key():
    """Interactive setup for The Odds API key."""
    print("🔗 THE ODDS API SETUP")
    print("=" * 60)
    print()
    print("To use real bookmaker odds, you need an API key from The Odds API.")
    print("Visit: https://the-odds-api.com/")
    print()
    print("Free tier includes:")
    print("  • 500 credits per month")
    print("  • 70+ sports coverage")
    print("  • 40+ bookmakers")
    print("  • Perfect for StakeBrain's conservative approach")
    print()
    
    # Check if API key already exists
    config_path = PROJECT_ROOT / "config" / "config.yaml"
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        current_key = config.get('apis', {}).get('odds_api', {}).get('api_key', '')
        
        if current_key and current_key != 'your_odds_api_key_here':
            print(f"✅ API key already configured: {current_key[:8]}...")
            
            update = input("Do you want to update the API key? (y/N): ").lower().strip()
            if update != 'y':
                print("✅ Using existing API key")
                return current_key
        
        print("📝 API Key Setup Options:")
        print("1. Enter your API key now")
        print("2. Use demo mode (simulated odds)")
        print("3. Skip setup (configure later)")
        
        choice = input("\nChoose option (1-3): ").strip()
        
        if choice == '1':
            api_key = input("\nEnter your The Odds API key: ").strip()
            
            if api_key and len(api_key) > 10:
                # Update config file
                config['apis']['odds_api']['api_key'] = api_key
                
                with open(config_path, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False, sort_keys=False)
                
                print(f"✅ API key saved to config/config.yaml")
                print(f"✅ Key: {api_key[:8]}...")
                return api_key
            else:
                print("❌ Invalid API key format")
                return None
        
        elif choice == '2':
            print("✅ Demo mode selected - will use simulated odds")
            print("   Real odds integration ready when you add API key")
            return None
        
        else:
            print("⏭️ Setup skipped - you can add API key to config/config.yaml later")
            return None
    
    except Exception as e:
        print(f"❌ Error setting up API key: {e}")
        return None

def test_api_connection(api_key: str = None):
    """Test connection to The Odds API."""
    if not api_key:
        print("⏭️ Skipping API test (no key provided)")
        return False
    
    print("\n🧪 Testing API connection...")
    
    try:
        from bookmaker_api import BookmakerAPI
        
        api = BookmakerAPI(api_key)
        sports = api.get_available_sports()
        
        if sports:
            print(f"✅ API connection successful!")
            print(f"✅ Found {len(sports)} supported sports")
            
            # Show some examples
            print("\n📊 Supported sports:")
            for sport in sports[:5]:
                print(f"   • {sport.get('title', sport.get('key'))}")
            
            if len(sports) > 5:
                print(f"   ... and {len(sports) - 5} more")
            
            return True
        else:
            print("❌ API connection failed - no sports data returned")
            return False
    
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def show_usage_info():
    """Show information about API usage and costs."""
    print("\n💡 THE ODDS API USAGE INFO")
    print("=" * 60)
    print()
    print("Free Tier (500 credits/month):")
    print("  • Cost: 1 credit per market per region")
    print("  • Example: h2h odds from US bookmakers = 1 credit")
    print("  • StakeBrain usage: ~100-200 credits/month")
    print()
    print("Conservative Usage Strategy:")
    print("  • Focus on h2h (moneyline) markets")
    print("  • Use 1-2 regions (US, UK)")
    print("  • Update odds 2-3 times per day")
    print("  • Monitor usage with response headers")
    print()
    print("Rate Limiting:")
    print("  • Built-in protection against bursts")
    print("  • 2-second delays between requests")
    print("  • Automatic retry on rate limit errors")
    print()

def main():
    """Main setup function."""
    print("🚀 STAKEBRAIN ENHANCEMENT #4 SETUP")
    print("Betting Odds Integration with The Odds API")
    print("=" * 60)
    
    # Setup API key
    api_key = setup_odds_api_key()
    
    # Test connection if key provided
    if api_key:
        connection_ok = test_api_connection(api_key)
        
        if connection_ok:
            print("\n🎉 Setup completed successfully!")
            print("\n📋 Next steps:")
            print("1. Run: python bookmaker_api.py (test integration)")
            print("2. Run: python enhanced_odds_collection.py (update odds)")
            print("3. Check dashboard for real bookmaker odds")
        else:
            print("\n⚠️ Setup completed with warnings")
            print("   API key saved but connection test failed")
            print("   Check your API key and try again")
    else:
        print("\n✅ Setup completed in demo mode")
        print("\n📋 To enable real odds later:")
        print("1. Get API key from https://the-odds-api.com/")
        print("2. Add to config/config.yaml under apis.odds_api.api_key")
        print("3. Run: python bookmaker_api.py (test)")
    
    # Show usage information
    show_usage_info()
    
    print("\n🎯 Enhancement #4 setup complete!")

if __name__ == "__main__":
    main()
