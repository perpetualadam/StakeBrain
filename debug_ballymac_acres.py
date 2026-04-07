#!/usr/bin/env python3
"""
Debug the search for 'Ballymac Acres' to see the exact response.
"""

import requests
from bs4 import BeautifulSoup
import time

def debug_ballymac_acres_search():
    """Debug the search for Ballymac Acres specifically."""
    print("🔍 Debugging 'Ballymac Acres' Search")
    print("=" * 50)
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    search_url = "https://greyhoundstats.co.uk/complete_runner_stats.php"
    greyhound_name = "Ballymac Acres"
    
    print(f"🎯 Testing exact name: '{greyhound_name}'")
    
    try:
        # Use the correct parameter name
        search_data = {'dogref': greyhound_name}
        
        print(f"📤 Sending POST request to: {search_url}")
        print(f"📤 Data: {search_data}")
        
        response = session.post(search_url, data=search_data, timeout=30)
        print(f"📥 Response status: {response.status_code}")
        print(f"📥 Response URL: {response.url}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Save the full response
            with open('ballymac_acres_response.html', 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"💾 Saved full response to: ballymac_acres_response.html")
            
            # Look for the results header
            text = response.text
            
            # Check for "Results for" text
            if "Results for" in text:
                print(f"✅ Found 'Results for' in response")
                
                # Extract the results section
                lines = text.split('\n')
                for i, line in enumerate(lines):
                    if "Results for" in line:
                        print(f"📄 Results line: {line.strip()}")
                        # Show next few lines for context
                        for j in range(1, 6):
                            if i + j < len(lines):
                                print(f"   +{j}: {lines[i + j].strip()}")
                        break
            else:
                print(f"❌ No 'Results for' found in response")
            
            # Look for the statistics table
            tables = soup.find_all('table')
            print(f"📊 Found {len(tables)} table(s)")
            
            for i, table in enumerate(tables):
                rows = table.find_all('tr')
                if len(rows) > 0:
                    print(f"\n   Table {i+1}: {len(rows)} rows")
                    
                    # Check for data in first few rows
                    for j, row in enumerate(rows[:3]):
                        cells = row.find_all(['td', 'th'])
                        if cells:
                            cell_texts = [cell.get_text(strip=True) for cell in cells if cell.get_text(strip=True)]
                            if cell_texts:
                                print(f"      Row {j+1}: {cell_texts}")
            
            # Look for specific indicators of no results
            no_result_indicators = [
                "0 runs", "0 wins", "no results", "not found", 
                "no greyhound", "no data", "no records"
            ]
            
            found_indicators = []
            for indicator in no_result_indicators:
                if indicator.lower() in text.lower():
                    found_indicators.append(indicator)
            
            if found_indicators:
                print(f"⚠️  Found 'no results' indicators: {found_indicators}")
            
            # Check if this is actually showing results for the greyhound
            if "Ballymac Acres" in text:
                print(f"✅ Found 'Ballymac Acres' in response text")
            elif "Ballymac" in text:
                print(f"⚠️  Found 'Ballymac' but not 'Ballymac Acres'")
            else:
                print(f"❌ No mention of 'Ballymac' in response")
            
            # Look for any actual race data
            race_indicators = ["Date", "Track", "Trap", "Grade", "Distance", "Time", "Position"]
            found_race_data = []
            
            for indicator in race_indicators:
                if indicator in text and text.count(indicator) > 1:  # More than just header
                    found_race_data.append(indicator)
            
            if found_race_data:
                print(f"🏁 Found potential race data columns: {found_race_data}")
            else:
                print(f"❌ No race data columns found")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_variations():
    """Test different variations of the name."""
    print(f"\n🧪 Testing Name Variations")
    print("=" * 40)
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    search_url = "https://greyhoundstats.co.uk/complete_runner_stats.php"
    
    # Try different variations
    variations = [
        "Ballymac Acres",
        "BALLYMAC ACRES",
        "ballymac acres",
        "Ballymac",
        "Acres",
        "Ballymac*",  # Wildcard
        "Ballymac%",  # SQL wildcard
    ]
    
    for variation in variations:
        print(f"\n🔍 Testing: '{variation}'")
        
        try:
            search_data = {'dogref': variation}
            response = session.post(search_url, data=search_data, timeout=30)
            
            if response.status_code == 200:
                text = response.text
                
                # Quick check for results
                if "Results for" in text:
                    if "0" in text and ("runs" in text or "wins" in text):
                        print(f"   ⚠️  Found results but 0 runs/wins")
                    else:
                        print(f"   ✅ Found results with potential data")
                        
                        # Save this response
                        filename = f"variation_{variation.replace(' ', '_').replace('*', 'star').replace('%', 'percent')}.html"
                        with open(filename, 'w', encoding='utf-8') as f:
                            f.write(response.text)
                        print(f"   💾 Saved to: {filename}")
                else:
                    print(f"   ❌ No results found")
            
            time.sleep(2)  # Rate limiting
            
        except Exception as e:
            print(f"   ❌ Error: {e}")

def main():
    """Main debug function."""
    print("🐕 Ballymac Acres Debug Tool")
    print("=" * 60)
    
    # Debug the specific search
    debug_success = debug_ballymac_acres_search()
    
    if debug_success:
        # Test variations
        test_variations()
    
    print(f"\n📋 Debug Summary")
    print("=" * 30)
    print(f"   • Check ballymac_acres_response.html for the exact response")
    print(f"   • Check variation_*.html files for any successful matches")
    print(f"   • Look for patterns in the response structure")

if __name__ == "__main__":
    main()
