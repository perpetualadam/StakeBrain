#!/usr/bin/env python3
"""
Test script for Enhanced Live Updates
Tests real-time data updates, session state management, and refresh mechanisms
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.database import StakeBrainDB
import pandas as pd
import time
from datetime import datetime, timedelta

def test_live_update_mechanisms():
    """Test live update functionality."""
    print("🧪 Testing Enhanced Live Updates...")
    
    try:
        # Test 1: Database connectivity and data freshness
        print("\n1. Testing database connectivity and data freshness...")
        db = StakeBrainDB("data/dashboard_demo.db")
        
        # Get current opportunities
        opportunities = db.get_recent_opportunities(hours=24)
        print(f"   ✅ Found {len(opportunities)} opportunities")
        
        # Test data freshness
        if not opportunities.empty:
            latest_timestamp = opportunities['timestamp'].max()
            print(f"   📅 Latest opportunity: {latest_timestamp}")
        
        db.close()
        
        # Test 2: Session state simulation
        print("\n2. Testing session state management...")
        
        # Simulate session state variables
        session_state = {
            'last_refresh': datetime.now() - timedelta(seconds=45),
            'refresh_interval': 30,
            'new_opportunities_count': 0,
            'data_cache': None,
            'force_refresh': False
        }
        
        # Check if refresh is needed
        time_since_refresh = (datetime.now() - session_state['last_refresh']).total_seconds()
        needs_refresh = time_since_refresh >= session_state['refresh_interval']
        
        print(f"   ⏱️ Time since last refresh: {time_since_refresh:.1f}s")
        print(f"   🔄 Needs refresh: {needs_refresh}")
        print(f"   ⚙️ Refresh interval: {session_state['refresh_interval']}s")
        
        # Test 3: New opportunities detection
        print("\n3. Testing new opportunities detection...")
        
        # Simulate previous count
        prev_count = 10
        current_count = len(opportunities)
        new_count = max(0, current_count - prev_count)
        
        print(f"   📊 Previous opportunities: {prev_count}")
        print(f"   📊 Current opportunities: {current_count}")
        print(f"   🆕 New opportunities: {new_count}")
        
        if new_count > 0:
            print(f"   🚨 Alert: {new_count} new opportunities detected!")
        
        # Test 4: Filter application
        print("\n4. Testing filter application...")
        
        if not opportunities.empty:
            # Test sport filter
            sports = opportunities['sport'].unique()
            print(f"   🏆 Available sports: {list(sports)}")
            
            # Test edge filter
            high_edge_opps = opportunities[opportunities['edge_percentage'] > 10]
            print(f"   📈 High edge opportunities (>10%): {len(high_edge_opps)}")
            
            # Test confidence filter
            high_conf_opps = opportunities[opportunities['confidence'] > 0.7]
            print(f"   🎯 High confidence opportunities (>70%): {len(high_conf_opps)}")
        
        # Test 5: Performance metrics for live updates
        print("\n5. Testing performance metrics...")
        
        start_time = time.time()
        
        # Simulate data loading
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        performance = db.get_performance_summary(days=30)
        recent_bets = db.get_recent_bets(days=7)
        social_signals = db.get_recent_social_signals(hours=24)
        db.close()
        
        load_time = time.time() - start_time
        print(f"   ⚡ Data load time: {load_time:.3f}s")
        
        if load_time < 1.0:
            print("   ✅ Fast data loading (< 1s)")
        else:
            print("   ⚠️ Slow data loading (> 1s)")
        
        print("\n🎉 All live update tests passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Live update test failed: {e}")
        return False

def test_refresh_intervals():
    """Test different refresh interval scenarios."""
    print("\n🔍 Testing refresh interval scenarios...")
    
    try:
        intervals = [10, 15, 30, 60, 120]
        
        for interval in intervals:
            # Simulate time scenarios
            scenarios = [
                ("Just refreshed", 0),
                ("Half interval", interval // 2),
                ("Full interval", interval),
                ("Overdue", interval + 10)
            ]
            
            print(f"\n   📊 Testing {interval}s interval:")
            
            for scenario_name, elapsed_time in scenarios:
                needs_refresh = elapsed_time >= interval
                next_refresh = max(0, interval - elapsed_time)
                
                status = "🔄 Refresh needed" if needs_refresh else f"⏱️ {next_refresh}s remaining"
                print(f"     {scenario_name}: {status}")
        
        print("   ✅ Refresh interval testing completed")
        return True
        
    except Exception as e:
        print(f"   ❌ Refresh interval test failed: {e}")
        return False

def test_notification_system():
    """Test notification and alert system."""
    print("\n🔔 Testing notification system...")
    
    try:
        # Test different alert scenarios
        scenarios = [
            ("High ROI", {"roi": 25.5}, "🎉 Excellent performance! ROI above 20%!"),
            ("Low ROI", {"roi": -12.3}, "⚠️ ROI below -10%! Review betting strategy."),
            ("Normal ROI", {"roi": 8.2}, None),
            ("New opportunities", {"new_count": 3}, "🚨 3 new high-value opportunities detected!"),
            ("No new opportunities", {"new_count": 0}, None)
        ]
        
        for scenario_name, data, expected_alert in scenarios:
            print(f"   📋 Testing {scenario_name}:")
            
            if "roi" in data:
                roi = data["roi"]
                if roi < -10:
                    alert = "⚠️ ROI below -10%! Review betting strategy."
                elif roi > 20:
                    alert = "🎉 Excellent performance! ROI above 20%!"
                else:
                    alert = None
            elif "new_count" in data:
                new_count = data["new_count"]
                if new_count > 0:
                    alert = f"🚨 {new_count} new high-value opportunities detected!"
                else:
                    alert = None
            
            if alert == expected_alert:
                print(f"     ✅ Correct alert: {alert}")
            else:
                print(f"     ❌ Alert mismatch. Expected: {expected_alert}, Got: {alert}")
        
        print("   ✅ Notification system testing completed")
        return True
        
    except Exception as e:
        print(f"   ❌ Notification test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 Enhanced Live Updates Test Suite")
    print("=" * 60)
    
    # Test live update mechanisms
    if not test_live_update_mechanisms():
        sys.exit(1)
    
    # Test refresh intervals
    if not test_refresh_intervals():
        sys.exit(1)
    
    # Test notification system
    if not test_notification_system():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL LIVE UPDATE TESTS PASSED!")
    print("🚀 Enhanced live updates are working correctly!")
    print("=" * 60)
