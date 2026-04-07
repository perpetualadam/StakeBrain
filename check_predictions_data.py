#!/usr/bin/env python3
"""
Check predictions data in the database
"""

from data.database import StakeBrainDB
from datetime import datetime
import sqlite3

def check_predictions():
    """Check the predictions data situation."""
    print('PREDICTIONS DATA INVESTIGATION')
    print('=' * 50)
    
    # Connect to production database
    db = StakeBrainDB('data/stakebrain_production.db')
    
    # Check total predictions
    cursor = db.connection.execute('SELECT COUNT(*) FROM predictions')
    total_predictions = cursor.fetchone()[0]
    print(f'Total predictions in database: {total_predictions}')
    
    # Check recent predictions (last 24 hours)
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM predictions 
        WHERE created_at > datetime('now', '-24 hours')
    ''')
    recent_predictions = cursor.fetchone()[0]
    print(f'Recent predictions (last 24 hours): {recent_predictions}')
    
    # Check predictions by model
    cursor = db.connection.execute('SELECT model_name, COUNT(*) FROM predictions GROUP BY model_name')
    model_counts = cursor.fetchall()
    print(f'Predictions by model:')
    for model, count in model_counts:
        print(f'   - {model}: {count}')
    
    # Check predictions date range
    cursor = db.connection.execute('SELECT MIN(created_at), MAX(created_at) FROM predictions')
    min_date, max_date = cursor.fetchone()
    print(f'Predictions date range: {min_date} to {max_date}')
    
    # Check odds data
    cursor = db.connection.execute('SELECT COUNT(*) FROM odds')
    total_odds = cursor.fetchone()[0]
    print(f'Total odds in database: {total_odds}')
    
    # Check recent odds
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM odds 
        WHERE timestamp > datetime('now', '-24 hours')
    ''')
    recent_odds = cursor.fetchone()[0]
    print(f'Recent odds (last 24 hours): {recent_odds}')
    
    # Sample recent predictions
    print(f'\nSAMPLE RECENT PREDICTIONS:')
    cursor = db.connection.execute('''
        SELECT p.created_at, p.model_name, p.market_type, p.selection, p.probability, p.confidence,
               h.name as home_team, a.name as away_team, f.start_time
        FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        LEFT JOIN teams h ON f.home_team_id = h.id
        LEFT JOIN teams a ON f.away_team_id = a.id
        WHERE p.created_at > datetime('now', '-7 days')
        ORDER BY p.created_at DESC
        LIMIT 10
    ''')
    recent_predictions_data = cursor.fetchall()
    if recent_predictions_data:
        for i, (created_at, model, market, selection, prob, conf, home, away, start_time) in enumerate(recent_predictions_data, 1):
            print(f'   {i}. {created_at} | {model} | {market} | {selection}')
            print(f'      {home} vs {away} | Prob: {prob:.3f} | Conf: {conf:.3f}')
            print(f'      Fixture: {start_time}')
    else:
        print('   No recent predictions found')
    
    # Check what opportunities query would return
    print(f'\nOPPORTUNITIES QUERY TEST:')
    cursor = db.connection.execute('''
        SELECT COUNT(*) FROM predictions p
        JOIN fixtures f ON p.fixture_id = f.id
        LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
        WHERE p.created_at > datetime('now', '-24 hours')
        AND p.probability * o.odds > 1.05
    ''')
    opportunities_count = cursor.fetchone()[0]
    print(f'Opportunities that would be returned: {opportunities_count}')
    
    db.close()

if __name__ == "__main__":
    check_predictions()
