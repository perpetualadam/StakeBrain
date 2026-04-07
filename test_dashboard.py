#!/usr/bin/env python3
"""
Test script for StakeBrain Dashboard
Tests database connectivity and data availability for dashboard
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.database import StakeBrainDB
import pandas as pd

def test_dashboard_data():
    """Test that dashboard data is available and properly formatted."""
    print("🧪 Testing StakeBrain Dashboard Data...")
    
    try:
        # Connect to dashboard database
        db = StakeBrainDB("data/dashboard_demo.db")
        
        # Test 1: Check opportunities
        print("\n1. Testing betting opportunities...")
        opportunities = db.get_recent_opportunities(hours=24)
        print(f"   ✅ Found {len(opportunities)} opportunities")
        if not opportunities.empty:
            print(f"   📊 Columns: {list(opportunities.columns)}")
            print(f"   🎯 Best edge: {opportunities['edge_percentage'].max():.1f}%")
        
        # Test 2: Check performance data
        print("\n2. Testing performance summary...")
        performance = db.get_performance_summary(days=30)
        print(f"   ✅ Performance data: {performance}")
        print(f"   💰 Total profit: ${performance['total_profit']:.2f}")
        print(f"   📈 ROI: {performance['roi']:.1f}%")
        
        # Test 3: Check recent bets
        print("\n3. Testing recent bets...")
        recent_bets = db.get_recent_bets(days=7)
        print(f"   ✅ Found {len(recent_bets)} recent bets")
        if not recent_bets.empty:
            print(f"   📊 Columns: {list(recent_bets.columns)}")
            print(f"   🏆 Win rate: {(recent_bets['result'] == 'win').mean():.1%}")
        
        # Test 4: Check social signals
        print("\n4. Testing social signals...")
        social_signals = db.get_recent_social_signals(hours=24)
        print(f"   ✅ Found {len(social_signals)} social signals")
        if not social_signals.empty:
            print(f"   📊 Signal types: {social_signals['signal_type'].value_counts().to_dict()}")
        
        db.close()
        
        print("\n🎉 All dashboard tests passed!")
        print("🚀 Dashboard is ready to run: python -m streamlit run dashboard/main.py")
        return True
        
    except Exception as e:
        print(f"\n❌ Dashboard test failed: {e}")
        return False

def test_dashboard_requirements():
    """Test that required packages are installed."""
    print("\n🔍 Testing dashboard requirements...")
    
    try:
        import streamlit
        print(f"   ✅ Streamlit {streamlit.__version__}")
    except ImportError:
        print("   ❌ Streamlit not installed: pip install streamlit")
        return False
    
    try:
        import plotly
        print(f"   ✅ Plotly {plotly.__version__}")
    except ImportError:
        print("   ❌ Plotly not installed: pip install plotly")
        return False
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 StakeBrain Dashboard Test Suite")
    print("=" * 60)
    
    # Test requirements
    if not test_dashboard_requirements():
        sys.exit(1)
    
    # Test data
    if not test_dashboard_data():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED - Dashboard Ready!")
    print("=" * 60)
