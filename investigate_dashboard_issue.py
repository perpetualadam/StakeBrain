#!/usr/bin/env python3
"""
Investigate dashboard data issue.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

def investigate_dashboard():
    """Investigate why dashboard appears empty."""
    print("DASHBOARD INVESTIGATION")
    print("=" * 50)

    db = StakeBrainDB("data/stakebrain_production.db")

    # Test the exact dashboard query
    print("Testing dashboard query...")
    opportunities_df = db.get_recent_opportunities(hours=24)
    print(f"   Query returned: {len(opportunities_df)} opportunities")

    if len(opportunities_df) > 0:
        print("Dashboard query working - data available")
        print(f"   Sports: {opportunities_df['sport'].value_counts().to_dict()}")
        print("   Top 3 opportunities:")
        for idx, row in opportunities_df.head(3).iterrows():
            print(f"      {row['home_team']} vs {row['away_team']} ({row['sport']}) - {row['edge_percentage']:.1f}%")
    else:
        print("Dashboard query returned no data")
        
        # Check predictions timing
        cursor = db.connection.execute('''
            SELECT COUNT(*) as total,
                   COUNT(CASE WHEN created_at > datetime("now", "-24 hours") THEN 1 END) as recent_24h,
                   COUNT(CASE WHEN created_at > datetime("now", "-1 hour") THEN 1 END) as recent_1h,
                   MIN(created_at) as earliest,
                   MAX(created_at) as latest
            FROM predictions
        ''')
        
        row = cursor.fetchone()
        total, recent_24h, recent_1h, earliest, latest = row
        print(f"   Predictions: {total} total, {recent_24h} in last 24h, {recent_1h} in last hour")
        print(f"   Date range: {earliest} to {latest}")
        
        # Check current time vs prediction times
        print(f"   Current time: {datetime.now().isoformat()}")
        
        # Check if predictions have odds
        cursor = db.connection.execute('''
            SELECT COUNT(DISTINCT p.id) as predictions_with_odds
            FROM predictions p
            JOIN odds o ON p.fixture_id = o.fixture_id 
                AND p.market_type = o.market_type 
                AND p.selection = o.selection
            WHERE p.created_at > datetime("now", "-24 hours")
        ''')
        
        predictions_with_odds = cursor.fetchone()[0]
        print(f"   Predictions with odds (last 24h): {predictions_with_odds}")
        
        # Check edge calculation
        cursor = db.connection.execute('''
            SELECT COUNT(*) as opportunities
            FROM predictions p
            JOIN odds o ON p.fixture_id = o.fixture_id 
                AND p.market_type = o.market_type 
                AND p.selection = o.selection
            WHERE p.created_at > datetime("now", "-24 hours")
            AND (p.probability * o.odds - 1) * 100 > 5.0
        ''')
        
        opportunities = cursor.fetchone()[0]
        print(f"   Opportunities with >5% edge (last 24h): {opportunities}")

    db.close()

if __name__ == "__main__":
    investigate_dashboard()
