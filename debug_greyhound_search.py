#!/usr/bin/env python3
"""
Debug the greyhound search functionality to understand the website structure.
"""

import requests
from bs4 import BeautifulSoup
import time

def debug_search_form():
    """Debug the search form structure."""
    print("🔍 Debugging Greyhound Search Form")
    print("=" * 50)
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    # First, get the search form page
    search_url = "https://greyhoundstats.co.uk/find_greyhound.php"
    
    try:
        print(f"📄 Fetching search form: {search_url}")
        response = session.get(search_url, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Look for forms
        forms = soup.find_all('form')
        print(f"   Found {len(forms)} form(s)")
        
        for i, form in enumerate(forms):
            print(f"\n   Form {i+1}:")
            print(f"      Action: {form.get('action', 'No action')}")
            print(f"      Method: {form.get('method', 'GET')}")
            
            # Look for input fields
            inputs = form.find_all(['input', 'select', 'textarea'])
            print(f"      Inputs: {len(inputs)}")
            
            for inp in inputs:
                name = inp.get('name', 'No name')
                input_type = inp.get('type', inp.name)
                value = inp.get('value', '')
                print(f"         • {input_type}: name='{name}', value='{value}'")
        
        # Look for any greyhound name input specifically
        greyhound_inputs = soup.find_all('input', {'name': lambda x: x and 'greyhound' in x.lower()})
        if greyhound_inputs:
            print(f"\n   🎯 Found greyhound-specific inputs:")
            for inp in greyhound_inputs:
                print(f"      • name='{inp.get('name')}', type='{inp.get('type')}'")
        
        # Look for any input with placeholder or label mentioning greyhound
        all_inputs = soup.find_all('input')
        for inp in all_inputs:
            placeholder = inp.get('placeholder', '').lower()
            if 'greyhound' in placeholder or 'name' in placeholder:
                print(f"\n   🎯 Found relevant input by placeholder:")
                print(f"      • name='{inp.get('name')}', placeholder='{inp.get('placeholder')}'")
        
        # Save the HTML for manual inspection
        with open('search_form_debug.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        print(f"\n   💾 Saved HTML to: search_form_debug.html")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def test_manual_search():
    """Try a manual search with different parameter names."""
    print(f"\n🧪 Testing Manual Search Parameters")
    print("=" * 50)
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    search_url = "https://greyhoundstats.co.uk/find_greyhound.php"
    test_name = "Ballymac"  # Try a partial name that might exist
    
    # Try different parameter combinations
    test_params = [
        {'greyhound_name': test_name},
        {'name': test_name},
        {'search': test_name},
        {'q': test_name},
        {'greyhound': test_name},
        {'dog_name': test_name},
        {'find': test_name}
    ]
    
    for i, params in enumerate(test_params):
        print(f"\n   Test {i+1}: {params}")
        
        try:
            # Try POST
            response = session.post(search_url, data=params, timeout=30)
            print(f"      POST Status: {response.status_code}")
            
            if response.status_code == 200:
                # Check if we got results
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for common result indicators
                result_indicators = [
                    'result', 'greyhound', 'race', 'track', 'time', 'position',
                    'win', 'place', 'rating', 'form'
                ]
                
                found_indicators = []
                for indicator in result_indicators:
                    if indicator.lower() in response.text.lower():
                        found_indicators.append(indicator)
                
                if found_indicators:
                    print(f"      🎯 Found result indicators: {found_indicators}")
                    
                    # Save this response for inspection
                    filename = f"search_result_{i+1}.html"
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(response.text)
                    print(f"      💾 Saved response to: {filename}")
                else:
                    print(f"      ❌ No result indicators found")
            
            time.sleep(2)  # Rate limiting
            
        except Exception as e:
            print(f"      ❌ Error: {e}")

def main():
    """Main debug function."""
    print("🐕 Greyhound Search Debug Tool")
    print("=" * 60)
    
    # Debug the form structure
    form_success = debug_search_form()
    
    if form_success:
        # Test manual searches
        test_manual_search()
    
    print(f"\n📋 Debug Summary")
    print("=" * 30)
    print(f"   • Check search_form_debug.html for form structure")
    print(f"   • Check search_result_*.html files for any successful responses")
    print(f"   • Look for the correct parameter names and form action")

if __name__ == "__main__":
    main()
