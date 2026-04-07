#!/usr/bin/env python3
"""
Monitor automated collection performance and data quality.
"""

import sys
sys.path.append('.')

from data.database import StakeBrainDB
import pandas as pd
from datetime import datetime, timedelta

def main():
    """Monitor automated collection performance."""
    print('=== AUTOMATED COLLECTION PERFORMANCE MONITORING ===')
    print()

    db = StakeBrainDB('data/stakebrain_production.db')

    # Check for new fixtures collected in the last 24 hours
    recent_query = '''
    SELECT sport_id, COUNT(*) as new_fixtures,
           COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_fixtures
    FROM fixtures 
    WHERE created_at > datetime('now', '-24 hours')
    GROUP BY sport_id
    ORDER BY sport_id
    '''

    recent_df = pd.read_sql_query(recent_query, db.connection)
    print('📊 NEW FIXTURES COLLECTED (LAST 24 HOURS):')
    if len(recent_df) > 0:
        for _, row in recent_df.iterrows():
            sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
            github_pct = (row['github_fixtures'] / row['new_fixtures']) * 100 if row['new_fixtures'] > 0 else 0
            print(f'{sport_name}: {row["new_fixtures"]} new fixtures ({row["github_fixtures"]} from GitHub, {github_pct:.1f}%)')
    else:
        print('No new fixtures collected in the last 24 hours')

    print()

    # Check current data quality metrics
    quality_query = '''
    SELECT 
        COUNT(*) as total_fixtures,
        COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_fixtures,
        COUNT(CASE WHEN data_hash IS NULL THEN 1 END) as legacy_fixtures
    FROM fixtures
    '''

    quality_df = pd.read_sql_query(quality_query, db.connection)
    for _, row in quality_df.iterrows():
        github_pct = (row['github_fixtures'] / row['total_fixtures']) * 100 if row['total_fixtures'] > 0 else 0
        print(f'📈 CURRENT DATA QUALITY METRICS:')
        print(f'Total fixtures: {row["total_fixtures"]:,}')
        print(f'GitHub-attributed: {row["github_fixtures"]:,} ({github_pct:.1f}%)')
        print(f'Legacy fixtures: {row["legacy_fixtures"]:,}')

    print()

    # Check database performance
    print('🔧 DATABASE PERFORMANCE METRICS:')
    
    # Check database size
    size_query = '''
    SELECT page_count * page_size as size_bytes
    FROM pragma_page_count(), pragma_page_size()
    '''
    size_df = pd.read_sql_query(size_query, db.connection)
    db_size_mb = size_df.iloc[0]['size_bytes'] / (1024 * 1024)
    print(f'Database size: {db_size_mb:.1f} MB')
    
    # Check upcoming fixtures for next scheduled collection
    upcoming_query = '''
    SELECT sport_id, COUNT(*) as upcoming_count
    FROM fixtures 
    WHERE start_time > datetime('now')
    GROUP BY sport_id
    ORDER BY sport_id
    '''
    
    upcoming_df = pd.read_sql_query(upcoming_query, db.connection)
    print()
    print('🔮 UPCOMING FIXTURES FOR NEXT COLLECTION:')
    for _, row in upcoming_df.iterrows():
        sport_name = 'Tennis' if row['sport_id'] == 1 else 'Soccer' if row['sport_id'] == 2 else 'Greyhound'
        print(f'{sport_name}: {row["upcoming_count"]:,} upcoming fixtures')

    db.close()
    print()
    print('✅ Automated collection performance monitoring completed')

if __name__ == "__main__":
    main()
