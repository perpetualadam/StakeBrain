#!/usr/bin/env python3
"""
Test script for Configuration Interface
Tests configuration loading, updating, and validation
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import load_config, update_config
import yaml
import shutil
from datetime import datetime

def test_config_interface():
    """Test configuration interface functionality."""
    print("🧪 Testing Configuration Interface...")
    
    try:
        # Test 1: Load current configuration
        print("\n1. Testing configuration loading...")
        config = load_config("config/config.yaml")
        print(f"   ✅ Configuration loaded successfully")
        print(f"   💰 Current bankroll: ${config.get('betting', {}).get('bankroll', 0)}")
        print(f"   📊 Max stake: {config.get('betting', {}).get('max_stake_pct', 0)*100}%")
        
        # Test 2: Create backup
        print("\n2. Creating configuration backup...")
        backup_path = f"config/config_test_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"
        shutil.copy("config/config.yaml", backup_path)
        print(f"   ✅ Backup created: {backup_path}")
        
        # Test 3: Test configuration update
        print("\n3. Testing configuration update...")
        test_updates = {
            'betting': {
                'bankroll': 1500.0,
                'max_stake_pct': 0.03,
                'max_daily_stakes': 15
            },
            'dashboard': {
                'auto_refresh': 45
            }
        }
        
        update_config("config/config.yaml", test_updates)
        print("   ✅ Configuration updated successfully")
        
        # Test 4: Verify updates
        print("\n4. Verifying configuration updates...")
        updated_config = load_config("config/config.yaml")
        
        assert updated_config['betting']['bankroll'] == 1500.0, "Bankroll update failed"
        assert updated_config['betting']['max_stake_pct'] == 0.03, "Max stake update failed"
        assert updated_config['betting']['max_daily_stakes'] == 15, "Daily stakes update failed"
        assert updated_config['dashboard']['auto_refresh'] == 45, "Auto refresh update failed"
        
        print("   ✅ All updates verified successfully")
        print(f"   💰 New bankroll: ${updated_config['betting']['bankroll']}")
        print(f"   📊 New max stake: {updated_config['betting']['max_stake_pct']*100}%")
        
        # Test 5: Restore original configuration
        print("\n5. Restoring original configuration...")
        shutil.copy(backup_path, "config/config.yaml")
        restored_config = load_config("config/config.yaml")
        print("   ✅ Original configuration restored")
        print(f"   💰 Restored bankroll: ${restored_config['betting']['bankroll']}")
        
        # Clean up backup
        os.remove(backup_path)
        print(f"   🗑️ Backup file cleaned up")
        
        print("\n🎉 All configuration interface tests passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Configuration interface test failed: {e}")
        return False

def test_config_validation():
    """Test configuration validation."""
    print("\n🔍 Testing configuration validation...")
    
    try:
        # Test edge cases
        config = load_config("config/config.yaml")
        
        # Check required sections exist
        required_sections = ['betting', 'models', 'apis', 'dashboard']
        for section in required_sections:
            assert section in config, f"Missing required section: {section}"
        
        # Check betting parameters are within valid ranges
        betting = config['betting']
        assert 0 < betting.get('min_edge', 0) < 1, "Invalid min_edge range"
        assert 0 < betting.get('max_stake_pct', 0) < 1, "Invalid max_stake_pct range"
        assert betting.get('bankroll', 0) > 0, "Invalid bankroll value"
        assert betting.get('max_daily_stakes', 0) > 0, "Invalid max_daily_stakes value"
        
        print("   ✅ Configuration validation passed")
        return True
        
    except Exception as e:
        print(f"   ❌ Configuration validation failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 Configuration Interface Test Suite")
    print("=" * 60)
    
    # Test configuration interface
    if not test_config_interface():
        sys.exit(1)
    
    # Test validation
    if not test_config_validation():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL CONFIGURATION TESTS PASSED!")
    print("🚀 Configuration interface is ready to use!")
    print("=" * 60)
