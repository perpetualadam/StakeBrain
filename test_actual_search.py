#!/usr/bin/env python3
"""
Test actual search with the correct parameters and see the response.
"""

import requests
from bs4 import BeautifulSoup
import time

def test_actual_search():
    """Test the actual search with correct parameters."""
    print("🔍 Testing Actual Greyhound Search")
    print("=" * 50)
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    search_url = "https://greyhoundstats.co.uk/complete_runner_stats.php"
    
    # Try with a simple, common name
    test_names = ["Ballymac", "Swift", "Droopys", "Kinloch", "Sonic"]
    
    for test_name in test_names:
        print(f"\n🔍 Testing with: {test_name}")
        
        try:
            # Use the correct parameter name
            search_data = {'dogref': test_name}
            
            response = session.post(search_url, data=search_data, timeout=30)
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for specific greyhound data patterns
                text = response.text.lower()
                
                # Check for error messages
                if 'no results' in text or 'not found' in text or 'no greyhound' in text:
                    print(f"   ❌ No results found")
                elif 'error' in text:
                    print(f"   ❌ Error in response")
                else:
                    # Look for data tables or greyhound information
                    tables = soup.find_all('table')
                    print(f"   📊 Found {len(tables)} table(s)")
                    
                    # Look for specific greyhound data indicators
                    indicators = ['track', 'time', 'position', 'race', 'date', 'distance', 'going']
                    found_indicators = [ind for ind in indicators if ind in text]
                    
                    if found_indicators:
                        print(f"   ✅ Found data indicators: {found_indicators}")
                        
                        # Save the response for inspection
                        filename = f"actual_search_{test_name.lower()}.html"
                        with open(filename, 'w', encoding='utf-8') as f:
                            f.write(response.text)
                        print(f"   💾 Saved response to: {filename}")
                        
                        # Try to extract some basic data
                        extract_basic_data(soup, test_name)
                        
                        return True  # Found some data
                    else:
                        print(f"   ❌ No data indicators found")
            
            time.sleep(3)  # Rate limiting
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    return False

def extract_basic_data(soup, greyhound_name):
    """Try to extract basic data from the response."""
    print(f"   🔍 Extracting data for {greyhound_name}:")
    
    # Look for tables with data
    tables = soup.find_all('table')
    
    for i, table in enumerate(tables):
        rows = table.find_all('tr')
        if len(rows) > 1:  # Has header and data rows
            print(f"      Table {i+1}: {len(rows)} rows")
            
            # Check first few rows for data patterns
            for j, row in enumerate(rows[:3]):
                cells = row.find_all(['td', 'th'])
                if cells:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    if any(cell_texts):  # Not all empty
                        print(f"         Row {j+1}: {cell_texts[:5]}...")  # First 5 cells
    
    # Look for any text that might be greyhound names
    text = soup.get_text()
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Look for lines that might contain greyhound names (capitalized words)
    potential_names = []
    for line in lines:
        words = line.split()
        for word in words:
            if (len(word) > 3 and word[0].isupper() and 
                any(char.islower() for char in word[1:]) and
                not word.lower() in ['track', 'time', 'race', 'date', 'position']):
                potential_names.append(word)
    
    if potential_names:
        unique_names = list(set(potential_names))[:10]  # First 10 unique
        print(f"      Potential greyhound names found: {unique_names}")

if __name__ == "__main__":
    success = test_actual_search()
    if success:
        print("\n🎉 Found some data! Check the saved HTML files.")
    else:
        print("\n⚠️ No data found with any test names.")
