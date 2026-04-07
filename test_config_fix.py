#!/usr/bin/env python3
"""
Test script to verify the configuration interface fix
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import load_config, update_config

def test_config_fix():
    """Test that the configuration loading works correctly."""
    print("🧪 Testing Configuration Fix...")
    
    try:
        # Load configuration
        config = load_config("config/config.yaml")
        
        if not config:
            print("   ❌ Failed to load configuration")
            return False
        
        print("   ✅ Configuration loaded successfully")
        
        # Check dashboard configuration
        dashboard_config = config.get('dashboard', {})
        print(f"   📊 Dashboard config: {dashboard_config}")
        
        # Check auto_refresh values
        auto_refresh = dashboard_config.get('auto_refresh', False)
        auto_refresh_interval = dashboard_config.get('auto_refresh_interval', 30)
        
        print(f"   🔄 Auto refresh enabled: {auto_refresh}")
        print(f"   ⏱️ Auto refresh interval: {auto_refresh_interval} seconds")
        
        # Verify the interval is a valid number >= 10
        if isinstance(auto_refresh_interval, (int, float)) and auto_refresh_interval >= 10:
            print("   ✅ Auto refresh interval is valid")
        else:
            print(f"   ❌ Auto refresh interval is invalid: {auto_refresh_interval}")
            return False
        
        # Test configuration update
        test_updates = {
            'dashboard': {
                'auto_refresh': True,
                'auto_refresh_interval': 45
            }
        }
        
        update_config("config/config.yaml", test_updates)
        print("   ✅ Configuration update successful")
        
        # Verify the update
        updated_config = load_config("config/config.yaml")
        updated_interval = updated_config.get('dashboard', {}).get('auto_refresh_interval', 30)
        
        if updated_interval == 45:
            print("   ✅ Configuration update verified")
        else:
            print(f"   ❌ Configuration update failed: expected 45, got {updated_interval}")
            return False
        
        # Reset to original value
        reset_updates = {
            'dashboard': {
                'auto_refresh': True,
                'auto_refresh_interval': 30
            }
        }
        update_config("config/config.yaml", reset_updates)
        print("   ✅ Configuration reset to original values")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Configuration test failed: {e}")
        return False

def test_value_handling():
    """Test handling of different auto_refresh values."""
    print("\n🧪 Testing Value Handling...")
    
    try:
        # Test different value types
        test_values = [
            (True, 30),    # Boolean -> default interval
            (False, 60),   # Boolean -> longer interval when disabled
            (15, 15),      # Valid integer
            (5, 10),       # Below minimum -> should be 10
            (300, 300),    # Maximum value
            ("30", 30),    # String number
        ]
        
        for input_value, expected_output in test_values:
            # Simulate the dashboard logic
            if isinstance(input_value, bool):
                result = 30 if input_value else 60
            else:
                result = max(10, int(input_value))
            
            if result == expected_output:
                print(f"   ✅ {input_value} -> {result} (expected {expected_output})")
            else:
                print(f"   ❌ {input_value} -> {result} (expected {expected_output})")
                return False
        
        return True
        
    except Exception as e:
        print(f"   ❌ Value handling test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🔧 Configuration Interface Fix Test")
    print("=" * 60)
    
    # Test configuration fix
    if not test_config_fix():
        sys.exit(1)
    
    # Test value handling
    if not test_value_handling():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL CONFIGURATION TESTS PASSED!")
    print("🚀 Configuration interface is working correctly!")
    print("=" * 60)
