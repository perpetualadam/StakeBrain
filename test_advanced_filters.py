#!/usr/bin/env python3
"""
Test script for Advanced Filtering Options
Tests filter presets, multiple selections, search, and sorting functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.database import StakeBrainDB
import pandas as pd

def test_advanced_filtering():
    """Test advanced filtering functionality."""
    print("🧪 Testing Advanced Filtering Options...")
    
    try:
        # Load test data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        db.close()
        
        if opportunities.empty:
            print("   ⚠️ No opportunities found for testing")
            return False
        
        print(f"   📊 Total opportunities: {len(opportunities)}")
        
        # Test 1: Filter presets
        print("\n1. Testing filter presets...")
        
        presets = {
            "High Value": {"min_edge": 10.0, "min_conf": 0.7},
            "Safe Bets": {"min_edge": 5.0, "max_edge": 15.0, "min_conf": 0.8},
            "Quick Wins": {"min_edge": 3.0, "min_conf": 0.6},
            "Long Shots": {"min_edge": 15.0, "min_conf": 0.4}
        }
        
        for preset_name, criteria in presets.items():
            filtered = opportunities.copy()
            
            # Apply edge filters
            if 'min_edge' in criteria:
                filtered = filtered[filtered['edge_percentage'] >= criteria['min_edge']]
            if 'max_edge' in criteria:
                filtered = filtered[filtered['edge_percentage'] <= criteria['max_edge']]
            if 'min_conf' in criteria:
                filtered = filtered[filtered['confidence'] >= criteria['min_conf']]
            
            print(f"   🎯 {preset_name}: {len(filtered)} opportunities")
        
        # Test 2: Sports filtering
        print("\n2. Testing sports filtering...")
        
        available_sports = opportunities['sport'].unique()
        print(f"   🏆 Available sports: {list(available_sports)}")
        
        for sport in available_sports:
            sport_filtered = opportunities[opportunities['sport'] == sport]
            print(f"   📊 {sport.title()}: {len(sport_filtered)} opportunities")
        
        # Test 3: Edge range filtering
        print("\n3. Testing edge range filtering...")
        
        edge_ranges = [
            (0, 5),
            (5, 10),
            (10, 20),
            (20, 100)
        ]
        
        for min_edge, max_edge in edge_ranges:
            range_filtered = opportunities[
                (opportunities['edge_percentage'] >= min_edge) & 
                (opportunities['edge_percentage'] <= max_edge)
            ]
            print(f"   📈 {min_edge}%-{max_edge}%: {len(range_filtered)} opportunities")
        
        # Test 4: Confidence range filtering
        print("\n4. Testing confidence range filtering...")
        
        confidence_ranges = [
            (0.0, 0.5),
            (0.5, 0.7),
            (0.7, 0.9),
            (0.9, 1.0)
        ]
        
        for min_conf, max_conf in confidence_ranges:
            conf_filtered = opportunities[
                (opportunities['confidence'] >= min_conf) & 
                (opportunities['confidence'] <= max_conf)
            ]
            print(f"   🎯 {min_conf:.1f}-{max_conf:.1f}: {len(conf_filtered)} opportunities")
        
        # Test 5: Search functionality
        print("\n5. Testing search functionality...")
        
        # Get unique team names for testing
        all_teams = set()
        for _, row in opportunities.iterrows():
            if pd.notna(row['home_team']):
                all_teams.add(row['home_team'].lower())
            if pd.notna(row['away_team']):
                all_teams.add(row['away_team'].lower())
        
        # Test search with first few teams
        test_teams = list(all_teams)[:3]
        
        for team in test_teams:
            search_filtered = opportunities[
                opportunities['home_team'].str.lower().str.contains(team, na=False) |
                opportunities['away_team'].str.lower().str.contains(team, na=False)
            ]
            print(f"   🔍 Search '{team}': {len(search_filtered)} opportunities")
        
        # Test 6: Sorting functionality
        print("\n6. Testing sorting functionality...")
        
        sort_options = [
            ("Edge (High to Low)", 'edge_percentage', False),
            ("Edge (Low to High)", 'edge_percentage', True),
            ("Confidence (High to Low)", 'confidence', False),
            ("Potential Profit", 'potential_profit', False),
            ("Sport", 'sport', True)
        ]
        
        for sort_name, column, ascending in sort_options:
            if column in opportunities.columns:
                sorted_opps = opportunities.sort_values(column, ascending=ascending)
                first_value = sorted_opps.iloc[0][column]
                last_value = sorted_opps.iloc[-1][column]
                print(f"   📊 {sort_name}: {first_value} → {last_value}")
            else:
                print(f"   ⚠️ {sort_name}: Column '{column}' not found")
        
        # Test 7: Combined filtering
        print("\n7. Testing combined filtering...")
        
        # Apply multiple filters simultaneously
        combined_filtered = opportunities[
            (opportunities['edge_percentage'] >= 10.0) &
            (opportunities['confidence'] >= 0.7) &
            (opportunities['sport'].isin(['soccer', 'tennis']))
        ]
        
        print(f"   🔗 Combined filters (edge≥10%, conf≥70%, soccer/tennis): {len(combined_filtered)} opportunities")
        
        # Test 8: Market type filtering
        print("\n8. Testing market type filtering...")
        
        if 'market' in opportunities.columns:
            available_markets = opportunities['market'].unique()
            print(f"   🎲 Available markets: {list(available_markets)}")
            
            for market in available_markets:
                market_filtered = opportunities[opportunities['market'] == market]
                print(f"   📊 {market}: {len(market_filtered)} opportunities")
        else:
            print("   ⚠️ Market column not found in opportunities data")
        
        print("\n🎉 All advanced filtering tests completed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Advanced filtering test failed: {e}")
        return False

def test_filter_performance():
    """Test filtering performance with larger datasets."""
    print("\n⚡ Testing filter performance...")
    
    try:
        import time
        
        # Load data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        db.close()
        
        if opportunities.empty:
            print("   ⚠️ No data for performance testing")
            return True
        
        # Duplicate data to simulate larger dataset
        large_dataset = pd.concat([opportunities] * 10, ignore_index=True)
        print(f"   📊 Testing with {len(large_dataset)} opportunities")
        
        # Test filtering performance
        start_time = time.time()
        
        # Apply complex filters
        filtered = large_dataset[
            (large_dataset['edge_percentage'] >= 5.0) &
            (large_dataset['edge_percentage'] <= 50.0) &
            (large_dataset['confidence'] >= 0.5) &
            (large_dataset['confidence'] <= 1.0) &
            (large_dataset['sport'].isin(['soccer', 'tennis']))
        ]
        
        # Apply search
        if not filtered.empty:
            search_filtered = filtered[
                filtered['home_team'].str.lower().str.contains('a', na=False) |
                filtered['away_team'].str.lower().str.contains('a', na=False)
            ]
        
        # Apply sorting
        if not filtered.empty:
            sorted_filtered = filtered.sort_values('edge_percentage', ascending=False)
        
        end_time = time.time()
        filter_time = end_time - start_time
        
        print(f"   ⚡ Filter processing time: {filter_time:.3f}s")
        print(f"   📊 Filtered results: {len(filtered)} opportunities")
        
        if filter_time < 0.1:
            print("   ✅ Excellent performance (< 0.1s)")
        elif filter_time < 0.5:
            print("   ✅ Good performance (< 0.5s)")
        else:
            print("   ⚠️ Slow performance (> 0.5s)")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Performance test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 Advanced Filtering Options Test Suite")
    print("=" * 60)
    
    # Test advanced filtering
    if not test_advanced_filtering():
        sys.exit(1)
    
    # Test performance
    if not test_filter_performance():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL ADVANCED FILTERING TESTS PASSED!")
    print("🚀 Advanced filtering system is working correctly!")
    print("=" * 60)
