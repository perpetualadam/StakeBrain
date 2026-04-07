#!/usr/bin/env python3
"""
Performance tracking script for StakeBrain enhanced prediction system.
"""

import sys
sys.path.append('.')

from data.database import StakeBrainDB
import pandas as pd
import json
from datetime import datetime, timedelta
from pathlib import Path

def collect_data_metrics():
    """Collect current data coverage and quality metrics."""
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Overall data metrics
    total_query = '''
    SELECT 
        COUNT(*) as total_fixtures,
        COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_fixtures,
        COUNT(CASE WHEN start_time > datetime('now') THEN 1 END) as upcoming_fixtures
    FROM fixtures
    '''
    
    total_df = pd.read_sql_query(total_query, db.connection)
    total_metrics = total_df.iloc[0].to_dict()
    
    # Sport-specific metrics
    sport_query = '''
    SELECT sport_id,
           COUNT(*) as total_fixtures,
           COUNT(CASE WHEN data_hash IS NOT NULL THEN 1 END) as github_fixtures,
           COUNT(CASE WHEN start_time > datetime('now') THEN 1 END) as upcoming_fixtures,
           COUNT(CASE WHEN start_time >= date('now', '-1 year') THEN 1 END) as last_year_fixtures
    FROM fixtures
    GROUP BY sport_id
    ORDER BY sport_id
    '''
    
    sport_df = pd.read_sql_query(sport_query, db.connection)
    sport_metrics = {}
    for _, row in sport_df.iterrows():
        sport_name = 'tennis' if row['sport_id'] == 1 else 'soccer' if row['sport_id'] == 2 else 'greyhound'
        sport_metrics[sport_name] = {
            'total_fixtures': int(row['total_fixtures']),
            'github_fixtures': int(row['github_fixtures']),
            'upcoming_fixtures': int(row['upcoming_fixtures']),
            'last_year_fixtures': int(row['last_year_fixtures']),
            'github_percentage': (row['github_fixtures'] / row['total_fixtures']) * 100 if row['total_fixtures'] > 0 else 0
        }
    
    db.close()
    
    return {
        'total_metrics': {
            'total_fixtures': int(total_metrics['total_fixtures']),
            'github_fixtures': int(total_metrics['github_fixtures']),
            'upcoming_fixtures': int(total_metrics['upcoming_fixtures']),
            'github_percentage': (total_metrics['github_fixtures'] / total_metrics['total_fixtures']) * 100 if total_metrics['total_fixtures'] > 0 else 0
        },
        'sport_metrics': sport_metrics
    }

def collect_prediction_metrics():
    """Collect prediction system performance metrics."""
    metrics = {
        'tennis': {
            'model_file_exists': Path('models/tennis/elo_model.pkl').exists(),
            'model_trained': False,
            'players_rated': 0,
            'last_training_date': None
        },
        'soccer': {
            'model_file_exists': Path('models/soccer/simplified_model.pkl').exists(),
            'model_trained': False,
            'teams_rated': 0,
            'last_training_date': None
        }
    }
    
    # Check tennis model
    if metrics['tennis']['model_file_exists']:
        try:
            import pickle
            with open('models/tennis/elo_model.pkl', 'rb') as f:
                tennis_model = pickle.load(f)
            metrics['tennis']['model_trained'] = True
            metrics['tennis']['players_rated'] = len(tennis_model['player_ratings'])
            metrics['tennis']['last_training_date'] = tennis_model.get('trained_date')
        except Exception:
            pass
    
    # Check soccer model
    if metrics['soccer']['model_file_exists']:
        try:
            import pickle
            with open('models/soccer/simplified_model.pkl', 'rb') as f:
                soccer_model = pickle.load(f)
            metrics['soccer']['model_trained'] = True
            metrics['soccer']['teams_rated'] = len(soccer_model['team_stats'])
            metrics['soccer']['last_training_date'] = soccer_model.get('trained_date')
        except Exception:
            pass
    
    return metrics

def collect_system_health_metrics():
    """Collect system health and performance metrics."""
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Database size
    size_query = '''
    SELECT page_count * page_size as size_bytes
    FROM pragma_page_count(), pragma_page_size()
    '''
    size_df = pd.read_sql_query(size_query, db.connection)
    db_size_mb = size_df.iloc[0]['size_bytes'] / (1024 * 1024)
    
    # Recent collection activity (last 24 hours)
    recent_query = '''
    SELECT COUNT(*) as recent_fixtures
    FROM fixtures 
    WHERE created_at > datetime('now', '-24 hours')
    '''
    recent_df = pd.read_sql_query(recent_query, db.connection)
    recent_fixtures = recent_df.iloc[0]['recent_fixtures']
    
    # Scheduler status (check if log file has recent entries)
    scheduler_active = False
    log_path = Path('logs/collection_scheduler.log')
    if log_path.exists():
        # Check if log file was modified in last hour
        import os
        last_modified = datetime.fromtimestamp(os.path.getmtime(log_path))
        scheduler_active = (datetime.now() - last_modified).total_seconds() < 3600
    
    db.close()
    
    return {
        'database_size_mb': round(db_size_mb, 1),
        'recent_fixtures_24h': int(recent_fixtures),
        'scheduler_active': scheduler_active,
        'last_check_time': datetime.now().isoformat()
    }

def save_performance_metrics(metrics):
    """Save metrics to both JSON and CSV formats."""
    timestamp = datetime.now().isoformat()
    
    # Create metrics directory if it doesn't exist
    metrics_dir = Path('metrics')
    metrics_dir.mkdir(exist_ok=True)
    
    # Save to JSON (machine-readable)
    json_path = metrics_dir / f'performance_metrics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(json_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    # Also update the latest metrics file
    latest_path = metrics_dir / 'latest_performance_metrics.json'
    with open(latest_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    # Save to CSV for trend analysis
    csv_path = metrics_dir / 'performance_trends.csv'
    
    # Flatten metrics for CSV
    flat_metrics = {
        'timestamp': timestamp,
        'total_fixtures': metrics['data_metrics']['total_metrics']['total_fixtures'],
        'github_fixtures': metrics['data_metrics']['total_metrics']['github_fixtures'],
        'github_percentage': metrics['data_metrics']['total_metrics']['github_percentage'],
        'upcoming_fixtures': metrics['data_metrics']['total_metrics']['upcoming_fixtures'],
        'tennis_fixtures': metrics['data_metrics']['sport_metrics']['tennis']['total_fixtures'],
        'tennis_github_pct': metrics['data_metrics']['sport_metrics']['tennis']['github_percentage'],
        'soccer_fixtures': metrics['data_metrics']['sport_metrics']['soccer']['total_fixtures'],
        'soccer_github_pct': metrics['data_metrics']['sport_metrics']['soccer']['github_percentage'],
        'tennis_model_trained': metrics['prediction_metrics']['tennis']['model_trained'],
        'tennis_players_rated': metrics['prediction_metrics']['tennis']['players_rated'],
        'soccer_model_trained': metrics['prediction_metrics']['soccer']['model_trained'],
        'soccer_teams_rated': metrics['prediction_metrics']['soccer']['teams_rated'],
        'database_size_mb': metrics['system_health']['database_size_mb'],
        'recent_fixtures_24h': metrics['system_health']['recent_fixtures_24h'],
        'scheduler_active': metrics['system_health']['scheduler_active']
    }
    
    # Append to CSV or create if doesn't exist
    df = pd.DataFrame([flat_metrics])
    if csv_path.exists():
        df.to_csv(csv_path, mode='a', header=False, index=False)
    else:
        df.to_csv(csv_path, index=False)
    
    return json_path, csv_path

def main():
    """Collect and save performance metrics."""
    print('=== STAKEBRAIN PERFORMANCE TRACKING ===')
    print()
    
    # Collect all metrics
    print('📊 Collecting data coverage metrics...')
    data_metrics = collect_data_metrics()
    
    print('🧠 Collecting prediction system metrics...')
    prediction_metrics = collect_prediction_metrics()
    
    print('🔧 Collecting system health metrics...')
    system_health = collect_system_health_metrics()
    
    # Combine all metrics
    all_metrics = {
        'collection_timestamp': datetime.now().isoformat(),
        'data_metrics': data_metrics,
        'prediction_metrics': prediction_metrics,
        'system_health': system_health
    }
    
    # Save metrics
    print('💾 Saving performance metrics...')
    json_path, csv_path = save_performance_metrics(all_metrics)
    
    # Display summary
    print()
    print('📈 CURRENT PERFORMANCE SUMMARY:')
    print(f"Total fixtures: {data_metrics['total_metrics']['total_fixtures']:,}")
    print(f"GitHub attribution: {data_metrics['total_metrics']['github_percentage']:.1f}%")
    print(f"Tennis model trained: {'✅' if prediction_metrics['tennis']['model_trained'] else '❌'}")
    print(f"Soccer model trained: {'✅' if prediction_metrics['soccer']['model_trained'] else '❌'}")
    print(f"Database size: {system_health['database_size_mb']} MB")
    print(f"Scheduler active: {'✅' if system_health['scheduler_active'] else '❌'}")
    print()
    print(f'📁 Metrics saved to:')
    print(f'   JSON: {json_path}')
    print(f'   CSV: {csv_path}')
    print()
    print('✅ Performance tracking completed')

if __name__ == "__main__":
    main()
